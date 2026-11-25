"""GreenRoots Allotment Management System - application entry point.

Sprint 2/3: the business logic is complete, so this entry point runs a console
demonstration of the main features. The Tkinter interface (Sprint 4) will
replace this demonstration and use the same facade.

Only modules permitted by the assessment brief are imported anywhere in the project.
"""

from greenroots.app_factory import build_application
from greenroots.common.errors import GreenRootsError
from greenroots.common.money import format_pence
from greenroots.demo_data import load_demo_data


def print_heading(text: str) -> None:
    print()
    print(text)
    print("-" * len(text))


def run_console_demo() -> None:
    app = build_application()
    load_demo_data(app)

    overview = app.system_overview()
    print_heading("GreenRoots Allotment Management System - overview")
    print(f"Sites: {overview['sites']}   Plots: {overview['plots']}   "
          f"Occupied: {overview['occupied']}   Available: {overview['available']}   "
          f"Unavailable: {overview['unavailable']}   Occupancy: {overview['occupancy_rate']}%")
    print(f"Plot holders: {overview['plot_holders']}   Active allocations: {overview['active_allocations']}")
    print(f"Charged: {format_pence(overview['charged_pence'])}   Paid: {format_pence(overview['paid_pence'])}   "
          f"Outstanding: {format_pence(overview['outstanding_pence'])}")

    for site in app.list_sites():
        summary = app.site_summary(site.site_id)
        print_heading(f"Site summary: {summary['name']} ({summary['site_id']})")
        print(f"Manager: {summary['manager']}   Facilities: {', '.join(summary['facilities']) or 'none'}")
        print(f"Plots by status: {summary['plot_status']}   Occupancy: {summary['occupancy_rate']}%")
        print(f"Outstanding at this site: {format_pence(summary['outstanding_pence'])}")
        for line in summary["announcements"]:
            print(f"  {line}")

    print_heading("Outstanding balances")
    for row in app.outstanding_balances():
        print(f"{row['holder_id']}  {row['name']:<16} {row['membership']:<14} {format_pence(row['outstanding_pence'])}")

    print_heading("Business rule check: allocating an occupied plot")
    holder = app.list_plot_holders()[-1]
    occupied = app.list_plots(status="Occupied")[0]
    try:
        app.allocate_plot(holder.person_id, occupied.plot_id)
    except GreenRootsError as error:
        print(f"Rejected as expected: {error}")

    print_heading("Receipt for the next instalment of an instalment plan")
    charge = next(c for c in app.list_charges(unpaid_only=True) if c.payment_plan.instalment_count() > 1)
    print(app.record_payment(charge.charge_id, "Card").render())


def main() -> None:
    """Start the application."""
    run_console_demo()


if __name__ == "__main__":
    main()
