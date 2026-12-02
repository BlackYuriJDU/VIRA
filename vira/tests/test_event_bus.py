"""EventBus subscribe, publish, unsubscribe, wildcard and slow-subscriber tests."""
import asyncio
import unittest

from vira.kernel.event_bus import Event, EventBus


class EventBusTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.bus = EventBus(max_queue_size=100)
        await self.bus.start()

    async def asyncTearDown(self):
        await self.bus.stop()

    async def test_publish_reaches_a_type_subscriber(self):
        received = asyncio.Event()
        events = []

        async def callback(event):
            events.append(event)
            received.set()

        self.bus.subscribe("thing.happened", callback)
        await self.bus.publish(Event("thing.happened", data={"value": 7}))

        await asyncio.wait_for(received.wait(), timeout=1)
        self.assertEqual([event.type for event in events], ["thing.happened"])
        self.assertEqual(events[0].data, {"value": 7})

    async def test_wildcard_subscriber_receives_every_type(self):
        received = asyncio.Event()
        types = []

        async def callback(event):
            types.append(event.type)
            if len(types) == 2:
                received.set()

        self.bus.subscribe_all(callback)
        await self.bus.publish(Event("first"))
        await self.bus.publish(Event("second"))

        await asyncio.wait_for(received.wait(), timeout=1)
        self.assertEqual(types, ["first", "second"])

    async def test_unsubscribe_stops_delivery(self):
        calls = []

        async def callback(event):
            calls.append(event.type)

        self.assertTrue(self.bus.subscribe("thing", callback).startswith("thing:"))
        self.assertTrue(self.bus.unsubscribe("thing", callback))
        self.assertFalse(self.bus.unsubscribe("thing", callback))

        await self.bus.publish(Event("thing"))
        await asyncio.sleep(0.05)
        self.assertEqual(calls, [])

    async def test_unsubscribe_all_removes_type_and_wildcard_subscriptions(self):
        calls = []

        async def callback(event):
            calls.append(event.type)

        self.bus.subscribe("one", callback)
        self.bus.subscribe("two", callback)
        self.bus.subscribe_all(callback)

        self.assertTrue(self.bus.unsubscribe_all(callback))
        self.assertFalse(self.bus.unsubscribe_all(callback))

        await self.bus.publish(Event("one"))
        await self.bus.publish(Event("two"))
        await asyncio.sleep(0.05)
        self.assertEqual(calls, [])

    async def test_a_slow_subscriber_does_not_block_another(self):
        fast_done = asyncio.Event()
        slow_done = asyncio.Event()

        async def slow(event):
            await asyncio.sleep(0.2)
            slow_done.set()

        async def fast(event):
            fast_done.set()

        self.bus.subscribe("thing", slow)
        self.bus.subscribe("thing", fast)
        await self.bus.publish(Event("thing"))

        await asyncio.wait_for(fast_done.wait(), timeout=1)
        self.assertFalse(slow_done.is_set())

        await asyncio.wait_for(slow_done.wait(), timeout=1)
