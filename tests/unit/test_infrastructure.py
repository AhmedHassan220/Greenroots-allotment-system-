"""Class-level tests: repository, observer, factory, charge calculator and payment processor."""

import random
import unittest

from greenroots.business.charging import ChargeCalculator
from greenroots.business.factories import PlotHolderFactory
from greenroots.business.observer import Observable
from greenroots.business.payment_service import PaymentProcessor
from greenroots.common.errors import NotFoundError, ValidationError
from greenroots.data_access import InMemoryRepository
from greenroots.models import ConcessionaryMember, PaymentMethod, Plot, StandardMember


class TestInMemoryRepository(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryRepository("Site")
        self.repo.add("S-0001", "Riverside")
        self.repo.add("S-0002", "Oakfield")

    def test_duplicate_and_missing_ids(self):
        """UT-19 Duplicate IDs are rejected; missing IDs raise NotFoundError with the entity name."""
        with self.assertRaises(ValidationError):
            self.repo.add("S-0001", "Copy")
        with self.assertRaises(NotFoundError) as ctx:
            self.repo.get("S-9999")
        self.assertIn("Site S-9999", str(ctx.exception))


class TestObservable(unittest.TestCase):
    def test_notifies_objects_and_functions(self):
        """UT-20 Observers with update() and plain functions are both notified."""
        subject, received = Observable(), []

        class View:
            def update(self, event):
                received.append(("view", event))

        view = View()
        subject.subscribe(view)
        subject.subscribe(lambda event: received.append(("fn", event)))
        subject.subscribe(view)  # duplicate ignored
        subject.notify("sites_changed")
        self.assertEqual(received, [("view", "sites_changed"), ("fn", "sites_changed")])
        subject.unsubscribe(view)
        self.assertEqual(subject.observer_count, 1)


class TestFactoryCalculatorProcessor(unittest.TestCase):
    details = ("H-0001", "Bilal Ahmed", "bilalahmed@gmail.com", "07700900201", "4 Elm Close")

    def test_factory_creates_the_right_subclass(self):
        """UT-21 The factory chooses the subclass from the membership type."""
        self.assertIsInstance(PlotHolderFactory.create("standard", *self.details), StandardMember)
        member = PlotHolderFactory.create("Concessionary", *self.details, concession_reason="Student")
        self.assertIsInstance(member, ConcessionaryMember)
        with self.assertRaises(ValidationError):
            PlotHolderFactory.create("gold", *self.details)

    def test_calculator_standard_and_concessionary(self):
        """UT-22 Charge rules: 250 m² standard = £115.00, 125 m² concessionary = £40.00."""
        calc = ChargeCalculator()
        standard = PlotHolderFactory.create("standard", *self.details)
        concession = PlotHolderFactory.create("concessionary", *self.details, concession_reason="Senior")
        self.assertEqual(calc.calculate(Plot("P-1", "S-1", 250, "A"), standard).total_pence, 11500)
        self.assertEqual(calc.calculate(Plot("P-2", "S-1", 125, "B"), concession).total_pence, 4000)

    def test_processor_simulates_declines(self):
        """UT-23 With a 100% decline rate cards are declined but cash is accepted."""
        processor = PaymentProcessor(decline_rate=1.0, rng=random.Random(1))
        self.assertFalse(processor.process(1000, PaymentMethod.CARD))
        self.assertTrue(processor.process(1000, PaymentMethod.CASH))
        self.assertFalse(PaymentProcessor().process(0, PaymentMethod.CASH))
        with self.assertRaises(ValidationError):
            PaymentProcessor(decline_rate=1.5)


if __name__ == "__main__":
    unittest.main()
