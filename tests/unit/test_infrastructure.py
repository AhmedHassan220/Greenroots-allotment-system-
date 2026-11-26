"""Class-level tests: repository, ID generator, observer, factory, calculator, builder and processor."""

import random
import unittest
from datetime import date

from greenroots.business.charging import ChargeCalculator, ChargeRates
from greenroots.business.factories import PlotHolderFactory
from greenroots.business.observer import Observable
from greenroots.business.payment_service import PaymentProcessor
from greenroots.business.receipts import ReceiptBuilder
from greenroots.common.errors import NotFoundError, ValidationError
from greenroots.data_access import IdGenerator, InMemoryRepository
from greenroots.models import ConcessionaryMember, PaymentMethod, Plot, StandardMember


class TestInMemoryRepository(unittest.TestCase):
    def setUp(self):
        self.repo = InMemoryRepository("Site")
        self.repo.add("S-0001", "Riverside")
        self.repo.add("S-0002", "Oakfield")

    def test_add_get_exists_count(self):
        """UT-56 Records are stored and found by ID."""
        self.assertEqual(self.repo.get("S-0001"), "Riverside")
        self.assertTrue(self.repo.exists("S-0002"))
        self.assertIn("S-0002", self.repo)
        self.assertEqual((self.repo.count(), len(self.repo)), (2, 2))

    def test_duplicate_and_missing_ids(self):
        """UT-57 Duplicate IDs are rejected; missing IDs raise NotFoundError with the entity name."""
        with self.assertRaises(ValidationError):
            self.repo.add("S-0001", "Copy")
        with self.assertRaises(NotFoundError) as ctx:
            self.repo.get("S-9999")
        self.assertIn("Site S-9999", str(ctx.exception))

    def test_remove_find_and_copy(self):
        """UT-58 remove, find and find_first work; get_all returns a copy in insertion order."""
        self.assertEqual(self.repo.find(lambda s: s.startswith("O")), ["Oakfield"])
        self.assertIsNone(self.repo.find_first(lambda s: s == "Meadow"))
        self.repo.get_all().clear()
        self.assertEqual(self.repo.get_all(), ["Riverside", "Oakfield"])
        self.assertEqual(self.repo.remove("S-0001"), "Riverside")
        self.assertFalse(self.repo.exists("S-0001"))


class TestIdGenerator(unittest.TestCase):
    def test_sequences_per_prefix(self):
        """UT-59 BR-11: each prefix has its own counter and zero-padded width."""
        ids = IdGenerator()
        self.assertEqual([ids.next_id("P"), ids.next_id("P"), ids.next_id("S")], ["P-0001", "P-0002", "S-0001"])
        self.assertEqual(ids.next_id("TXN", 6), "TXN-000001")
        self.assertEqual(ids.last_number("P"), 2)

    def test_invalid_prefix(self):
        """UT-60 Prefixes must be upper-case letters."""
        for bad in ("", "p", "P1", "P-"):
            with self.subTest(prefix=bad), self.assertRaises(ValidationError):
                IdGenerator().next_id(bad)


class TestObservable(unittest.TestCase):
    def test_notifies_objects_and_functions(self):
        """UT-61 Observers with update() and plain functions are both notified."""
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

    def test_rejects_invalid_observer(self):
        """UT-62 An object that cannot receive events is rejected."""
        with self.assertRaises(TypeError):
            Observable().subscribe(42)


class TestFactoryCalculatorBuilderProcessor(unittest.TestCase):
    details = ("H-0001", "Amira Khan", "amira@example.com", "07700 900201", "4 Elm Close")

    def test_factory_creates_the_right_subclass(self):
        """UT-63 The factory chooses the subclass from the membership type."""
        self.assertIsInstance(PlotHolderFactory.create("standard", *self.details), StandardMember)
        member = PlotHolderFactory.create("Concessionary", *self.details, concession_reason="Student")
        self.assertIsInstance(member, ConcessionaryMember)
        with self.assertRaises(ValidationError):
            PlotHolderFactory.create("gold", *self.details)

    def test_calculator_standard_and_concessionary(self):
        """UT-64 Charge rules: 250 m² standard = £115.00, 125 m² concessionary = £40.00."""
        calc = ChargeCalculator(ChargeRates())
        standard = PlotHolderFactory.create("standard", *self.details)
        concession = PlotHolderFactory.create("concessionary", *self.details, concession_reason="Senior")
        self.assertEqual(calc.calculate(Plot("P-1", "S-1", 250, "A"), standard).total_pence, 11500)
        self.assertEqual(calc.calculate(Plot("P-2", "S-1", 125, "B"), concession).total_pence, 4000)

    def test_calculator_rounds_half_up_and_uses_injected_rates(self):
        """UT-65 Fractional pence round half up; different rates can be injected (no Singleton)."""
        calc = ChargeCalculator(ChargeRates(rent_per_m2_pence=1, facilities_levy_pence=0))
        concession = PlotHolderFactory.create("concessionary", *self.details, concession_reason="Senior")
        breakdown = calc.calculate(Plot("P-1", "S-1", 101, "A"), concession)   # 101p rent, 50.5p discount
        self.assertEqual((breakdown.plot_rent_pence, breakdown.concession_discount_pence), (101, 51))
        with self.assertRaises(ValidationError):
            ChargeRates(rent_per_m2_pence=-1)

    def test_receipt_builder_needs_a_payment(self):
        """UT-66 Builder: build() without a payment fails."""
        with self.assertRaises(ValidationError):
            ReceiptBuilder("RC-0001").issued_on(date(2026, 11, 25)).build()

    def test_processor_simulates_declines(self):
        """UT-67 With a 100% decline rate cards are declined but cash is accepted."""
        processor = PaymentProcessor(decline_rate=1.0, rng=random.Random(1))
        self.assertFalse(processor.process(1000, PaymentMethod.CARD))
        self.assertTrue(processor.process(1000, PaymentMethod.CASH))
        self.assertFalse(PaymentProcessor().process(0, PaymentMethod.CASH))
        with self.assertRaises(ValidationError):
            PaymentProcessor(decline_rate=1.5)


if __name__ == "__main__":
    unittest.main()
