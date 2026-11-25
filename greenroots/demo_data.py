"""Fictitious demonstration data (data protection by design).

All people are invented. Emails use the reserved example.com domain and phone
numbers use the 07700 900xxx range that Ofcom reserves for drama, so no real
person's data is ever stored. The data is loaded into memory only.
"""

from datetime import date, timedelta

from greenroots.business.facade import GreenRootsFacade


def load_demo_data(app: GreenRootsFacade, today: date | None = None) -> None:
    """Populate an empty application with three sites and realistic activity."""
    today = today or date.today()

    def days_ago(n: int) -> date:
        return today - timedelta(days=n)

    helen = app.add_site_manager("Helen Carter", "helen.carter@example.com", "07700 900101")
    raj = app.add_site_manager("Rajesh Patel", "rajesh.patel@example.com", "07700 900102")

    riverside = app.add_site("Riverside Allotments", "Riverside Lane, Greenfield",
                             "Large site beside the river with 6 plots.", helen.person_id)
    oakfield = app.add_site("Oakfield Community Gardens", "Oakfield Road, Greenfield",
                            "Community site with raised beds.", raj.person_id)
    meadow = app.add_site("Meadow Lane Plots", "Meadow Lane, Greenfield", "Small new site.")

    for site, name, text in [(riverside, "Water supply", "Standpipes on every row"),
                             (riverside, "Tool shed", "Shared hand tools and wheelbarrows"),
                             (riverside, "Composting area", "Three-bay compost bins"),
                             (oakfield, "Water supply", "Rainwater butts and one tap"),
                             (oakfield, "Toilets", "Composting toilet near the gate")]:
        app.add_facility(site.site_id, name, text)

    r = [app.add_plot(riverside.site_id, size, loc) for size, loc in
         [(250, "Row A, Plot 1"), (250, "Row A, Plot 2"), (125, "Row B, Plot 1"),
          (125, "Row B, Plot 2"), (250, "Row C, Plot 1"), (62.5, "Row C, Plot 2")]]
    o = [app.add_plot(oakfield.site_id, size, loc) for size, loc in
         [(250, "Bed 1"), (125, "Bed 2"), (125, "Bed 3"), (250, "Bed 4")]]
    m = [app.add_plot(meadow.site_id, size, loc) for size, loc in [(125, "Plot 1"), (125, "Plot 2")]]
    app.set_plot_available(r[5].plot_id, False)  # under maintenance

    holders = [
        app.register_plot_holder("standard", "Amira Khan", "amira.khan@example.com", "07700 900201",
                                 "4 Elm Close, Greenfield"),
        app.register_plot_holder("standard", "Tom Fletcher", "tom.fletcher@example.com", "07700 900202",
                                 "9 Mill Street, Greenfield"),
        app.register_plot_holder("concessionary", "Margaret Lewis", "margaret.lewis@example.com", "07700 900203",
                                 "2 Church Walk, Greenfield", "Senior citizen"),
        app.register_plot_holder("standard", "Daniel Osei", "daniel.osei@example.com", "07700 900204",
                                 "15 Park View, Greenfield"),
        app.register_plot_holder("concessionary", "Priya Sharma", "priya.sharma@example.com", "07700 900205",
                                 "31 Station Road, Greenfield", "Full-time student"),
        app.register_plot_holder("standard", "George Evans", "george.evans@example.com", "07700 900206",
                                 "7 Hill Rise, Greenfield"),
    ]
    amira, tom, margaret, daniel, priya, george = holders

    _, c1 = app.allocate_plot(amira.person_id, r[0].plot_id, days_ago(200))
    _, c2 = app.allocate_plot(amira.person_id, r[2].plot_id, days_ago(150))
    _, c3 = app.allocate_plot(tom.person_id, r[1].plot_id, days_ago(120))
    _, c4 = app.allocate_plot(margaret.person_id, o[1].plot_id, days_ago(90))
    _, c5 = app.allocate_plot(daniel.person_id, o[0].plot_id, days_ago(60))
    _, c6 = app.allocate_plot(priya.person_id, r[3].plot_id, days_ago(30))
    old, c7 = app.allocate_plot(george.person_id, m[0].plot_id, days_ago(250))

    app.record_payment(c1.charge_id, "Bank Transfer", payment_date=days_ago(190))   # paid in full
    app.set_payment_plan(c3.charge_id, 3)
    app.record_payment(c3.charge_id, "Card", payment_date=days_ago(110))            # 1 of 3 instalments
    app.record_payment(c3.charge_id, "Card", payment_date=days_ago(80))             # 2 of 3 instalments
    app.record_payment(c4.charge_id, "Cash", payment_date=days_ago(85))             # concessionary, paid
    app.set_payment_plan(c5.charge_id, 2)
    app.record_payment(c5.charge_id, "Cheque", payment_date=days_ago(55))           # 1 of 2 instalments
    app.record_payment(c7.charge_id, "Cash", payment_date=days_ago(240))
    app.end_allocation(old.allocation_id, days_ago(20))                              # history kept (DD-04)

    app.publish_announcement(riverside.site_id, "Water off for pipe repairs",
                             "The water supply on Rows A and B will be off on Saturday morning.",
                             "Facility Closure", days_ago(3))
    app.publish_announcement(riverside.site_id, "Autumn seed swap",
                             "Bring spare seeds to the tool shed on Sunday at 11am.", "Event", days_ago(10))
    app.publish_announcement(oakfield.site_id, "Hedge cutting",
                             "Contractors will cut the boundary hedge next week.", "Maintenance", days_ago(1))
    app.publish_announcement(meadow.site_id, "Plots available",
                             "Two plots are available at Meadow Lane. Contact the office to apply.", "General", today)
    # c2 (Amira's second plot) and c6 (Priya) are left unpaid to show outstanding balances
