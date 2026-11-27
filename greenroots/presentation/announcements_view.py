"""Announcements screen: publish, update and remove site notices
(brief requirement (h), FR-H1 to FR-H3)."""

import tkinter as tk
from tkinter import ttk

from greenroots.business.facade import ANNOUNCEMENTS_CHANGED, SITES_CHANGED
from greenroots.models.enums import AnnouncementCategory
from greenroots.presentation.base_view import BaseView
from greenroots.presentation.widgets import PAD, DataTable, Field, choice, chosen_id, id_from_choice, toolbar

ALL_SITES = "(all sites)"
ALL_CATEGORIES = "(all categories)"


class AnnouncementsView(BaseView):
    key = "announcements"
    title = "Announcements"
    events = (ANNOUNCEMENTS_CHANGED, SITES_CHANGED)

    def build(self) -> None:
        top = ttk.Frame(self.frame)
        top.pack(fill="x", pady=(0, PAD))
        toolbar(top, [("Publish announcement…", self.publish), ("Edit…", self.edit),
                      ("Remove", self.remove)]).pack(side="left")
        self.category_filter = ttk.Combobox(top, state="readonly", width=18,
                                            values=[ALL_CATEGORIES] + [c.value for c in AnnouncementCategory])
        self.category_filter.set(ALL_CATEGORIES)
        self.category_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        self.category_filter.pack(side="right")
        self.site_filter = ttk.Combobox(top, state="readonly", width=32)
        self.site_filter.bind("<<ComboboxSelected>>", lambda _event: self.refresh())
        self.site_filter.pack(side="right", padx=PAD)
        ttk.Label(top, text="Show:").pack(side="right")

        self.caption = ttk.Label(self.frame, style="Caption.TLabel")
        self.caption.pack(fill="x")
        self.table = DataTable(self.frame, [
            ("id", "ID", 80), ("date", "Published", 95), ("site", "Site", 200), ("category", "Category", 120),
            ("title", "Title", 320)], height=10, on_select=self.show_selected)
        self.table.pack(fill="both", expand=True)

        details = ttk.LabelFrame(self.frame, text="Announcement", padding=PAD)
        details.pack(fill="both", expand=True, pady=(PAD * 2, 0))
        self.details_text = tk.Text(details, height=7, wrap="word", relief="flat", padx=4, pady=4,
                                    font="TkDefaultFont")
        self.details_text.pack(fill="both", expand=True)
        self.details_text.configure(state="disabled")

    def refresh(self) -> None:
        sites = {site.site_id: site.name for site in self.facade.list_sites()}
        site_choices = [ALL_SITES] + [choice(site_id, name) for site_id, name in sites.items()]
        current = self.site_filter.get()
        self.site_filter.configure(values=site_choices)
        self.site_filter.set(current if current in site_choices else ALL_SITES)

        category = self.category_filter.get()
        items = self.facade.list_announcements(site_id=id_from_choice(self.site_filter.get()) or None)
        if category != ALL_CATEGORIES:
            items = [a for a in items if a.category.value == category]
        self.table.load([(a.announcement_id, (a.announcement_id, a.publication_date.isoformat(),
                                              sites.get(a.site_id, a.site_id), a.category.value, a.title))
                         for a in items])
        if not self.table.selected_id() and items:
            self.table.select(items[0].announcement_id)
        self.caption.configure(text=f"{len(items)} announcement(s), newest first.")
        self.show_selected()

    def show_selected(self) -> None:
        announcement_id = self.table.selected_id()
        text = ""
        if announcement_id:
            a = self.facade.get_announcement(announcement_id)
            text = f"{a.title}\n{a.category.value}, published {a.publication_date.isoformat()}\n\n{a.description}"
        self.details_text.configure(state="normal")
        self.details_text.delete("1.0", "end")
        self.details_text.insert("1.0", text or "Select an announcement to read it.")
        self.details_text.configure(state="disabled")

    # ============================================================= actions
    def publish(self):
        sites = [choice(s.site_id, s.name) for s in self.facade.list_sites()]
        if not sites:
            self.show_info("Add a site before publishing announcements.")
            return None
        selected_site = self.site_filter.get()
        fields = [Field("site", "Site", "combo", sites, selected_site if selected_site in sites else sites[0]),
                  Field("title", "Title"),
                  Field("category", "Category", "combo", [c.value for c in AnnouncementCategory],
                        AnnouncementCategory.GENERAL.value),
                  Field("date", "Publication date", initial=self.facade.today().isoformat(), hint="YYYY-MM-DD"),
                  Field("description", "Description", "text")]
        return self.open_form("Publish announcement", fields, lambda v: self.facade.publish_announcement(
            chosen_id(v["site"], "a site"), v["title"], v["description"], v["category"], v["date"]),
            on_success=lambda a: self.table.select(a.announcement_id), submit_text="Publish")

    def edit(self):
        announcement_id = self.selected(self.table, "an announcement")
        if not announcement_id:
            return None
        a = self.facade.get_announcement(announcement_id)
        fields = [Field("title", "Title", initial=a.title),
                  Field("category", "Category", "combo", [c.value for c in AnnouncementCategory], a.category.value),
                  Field("date", "Publication date", initial=a.publication_date.isoformat(), hint="YYYY-MM-DD"),
                  Field("description", "Description", "text", initial=a.description)]
        return self.open_form(f"Edit announcement {announcement_id}", fields, lambda v: self.facade.update_announcement(
            announcement_id, v["title"], v["description"], v["category"], v["date"]))

    def remove(self):
        announcement_id = self.selected(self.table, "an announcement")
        if announcement_id and self.confirm(f"Remove announcement {announcement_id}?"):
            return self.run_action(self.facade.remove_announcement, announcement_id)
        return None
