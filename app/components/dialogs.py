from __future__ import annotations

from datetime import date

import customtkinter as ctk

from app.constants import (
    ACCENT_BLUE, ACCENT_RED, BG_BASE, BG_ELEVATED, BG_SURFACE, BG_BORDER,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    FONT_LG, FONT_SM, FONT_XS,
)
from app.utils.validation import sanitize_symbol, validate_quantity, validate_symbol_format


def _field_label(parent, text: str) -> ctk.CTkLabel:
    return ctk.CTkLabel(
        parent, text=text,
        font=ctk.CTkFont(size=FONT_SM),
        text_color=TEXT_SECONDARY, anchor="w",
    )


def _entry(parent, placeholder: str = "", width: int = 332) -> ctk.CTkEntry:
    return ctk.CTkEntry(
        parent, placeholder_text=placeholder, width=width, height=34,
        fg_color=BG_BASE, border_color=BG_BORDER,
        text_color=TEXT_PRIMARY, placeholder_text_color=TEXT_MUTED,
    )


class AddHoldingDialog(ctk.CTkToplevel):
    """Modal dialog. Returns (symbol, qty, purchase_price, purchase_date) or None."""

    def __init__(self, master) -> None:
        super().__init__(master)
        self.title("Add Holding")
        self.geometry("400x460")
        self.resizable(False, False)
        self.transient(master)
        self.configure(fg_color=BG_SURFACE)

        self.result: tuple[str, float, float | None, str | None] | None = None
        self._build()
        self.update_idletasks()
        self.after(50, self.grab_set)

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self, text="Add Holding",
            font=ctk.CTkFont(size=FONT_LG, weight="bold"), text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, padx=24, pady=(20, 4), sticky="w")

        _field_label(self, "Ticker Symbol").grid(row=1, column=0, padx=24, pady=(12, 0), sticky="w")
        self._symbol_entry = _entry(self, placeholder="e.g. AAPL")
        self._symbol_entry.grid(row=2, column=0, padx=24, pady=(4, 0), sticky="ew")

        _field_label(self, "Quantity").grid(row=3, column=0, padx=24, pady=(10, 0), sticky="w")
        self._qty_entry = _entry(self, placeholder="e.g. 10")
        self._qty_entry.grid(row=4, column=0, padx=24, pady=(4, 0), sticky="ew")

        _field_label(self, "Purchase Price  (optional)").grid(row=5, column=0, padx=24, pady=(10, 0), sticky="w")
        self._price_entry = _entry(self, placeholder="e.g. 150.00")
        self._price_entry.grid(row=6, column=0, padx=24, pady=(4, 0), sticky="ew")

        _field_label(self, "Purchase Date  (optional, YYYY-MM-DD)").grid(row=7, column=0, padx=24, pady=(10, 0), sticky="w")
        self._date_entry = _entry(self, placeholder=f"e.g. {date.today().isoformat()}")
        self._date_entry.grid(row=8, column=0, padx=24, pady=(4, 0), sticky="ew")

        self._error_label = ctk.CTkLabel(
            self, text="", text_color=ACCENT_RED,
            font=ctk.CTkFont(size=FONT_SM), anchor="w",
        )
        self._error_label.grid(row=9, column=0, padx=24, pady=(6, 0), sticky="w")

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=10, column=0, padx=24, pady=(10, 20), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame, text="Cancel",
            fg_color=BG_ELEVATED, hover_color=BG_BORDER, text_color=TEXT_SECONDARY,
            command=self.destroy,
        ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            btn_frame, text="Add Holding",
            fg_color=ACCENT_BLUE, hover_color="#2563EB", text_color="white",
            command=self._on_add,
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

        self._symbol_entry.bind("<Return>", lambda _: self._qty_entry.focus())
        self._qty_entry.bind("<Return>", lambda _: self._price_entry.focus())
        self._price_entry.bind("<Return>", lambda _: self._date_entry.focus())
        self._date_entry.bind("<Return>", lambda _: self._on_add())

    def _on_add(self) -> None:
        symbol = sanitize_symbol(self._symbol_entry.get())
        ok_sym, err = validate_symbol_format(symbol)
        if not ok_sym:
            self._error_label.configure(text=err)
            return

        ok_qty, qty = validate_quantity(self._qty_entry.get())
        if not ok_qty:
            self._error_label.configure(text="Quantity must be a positive number.")
            return

        price_str = self._price_entry.get().strip()
        purchase_price: float | None = None
        if price_str:
            ok_p, purchase_price = validate_quantity(price_str)
            if not ok_p:
                self._error_label.configure(text="Purchase price must be a positive number.")
                return

        date_str = self._date_entry.get().strip()
        purchase_date: str | None = None
        if date_str:
            try:
                date.fromisoformat(date_str)
                purchase_date = date_str
            except ValueError:
                self._error_label.configure(text="Date must be in YYYY-MM-DD format.")
                return

        self.result = (symbol, qty, purchase_price, purchase_date)
        self.destroy()

    def show(self) -> tuple[str, float, float | None, str | None] | None:
        self.wait_window()
        return self.result


class EditQuantityDialog(ctk.CTkToplevel):
    """Modal dialog to edit the quantity of an existing holding."""

    def __init__(self, master) -> None:
        super().__init__(master)
        self.title("Edit Quantity")
        self.geometry("380x250")
        self.resizable(False, False)
        self.transient(master)
        self.configure(fg_color=BG_SURFACE)
        self.result: float | None = None
        self._build()
        self.update_idletasks()
        self.after(50, self.grab_set)

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        self._heading = ctk.CTkLabel(
            self, text="Edit Quantity",
            font=ctk.CTkFont(size=FONT_LG, weight="bold"), text_color=TEXT_PRIMARY,
        )
        self._heading.grid(row=0, column=0, padx=24, pady=(20, 4), sticky="w")

        _field_label(self, "New Quantity").grid(row=1, column=0, padx=24, pady=(12, 0), sticky="w")
        self._qty_entry = _entry(self)
        self._qty_entry.grid(row=2, column=0, padx=24, pady=(4, 0), sticky="ew")

        self._error_label = ctk.CTkLabel(
            self, text="", text_color=ACCENT_RED, font=ctk.CTkFont(size=FONT_SM)
        )
        self._error_label.grid(row=3, column=0, padx=24, pady=(6, 0), sticky="w")

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=4, column=0, padx=24, pady=(12, 20), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame, text="Cancel",
            fg_color=BG_ELEVATED, hover_color=BG_BORDER, text_color=TEXT_SECONDARY,
            command=self.destroy,
        ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            btn_frame, text="Save",
            fg_color=ACCENT_BLUE, hover_color="#2563EB", text_color="white",
            command=self._on_save,
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

        self._qty_entry.bind("<Return>", lambda _: self._on_save())

    def _on_save(self) -> None:
        ok, qty = validate_quantity(self._qty_entry.get())
        if not ok:
            self._error_label.configure(text="Quantity must be a positive number.")
            return
        self.result = qty
        self.destroy()

    def show(self, symbol: str, current_qty: float) -> float | None:
        self._heading.configure(text=f"Edit {symbol}")
        self._qty_entry.delete(0, "end")
        self._qty_entry.insert(0, str(current_qty))
        self._qty_entry.select_range(0, "end")
        self.wait_window()
        return self.result


class ConfirmDialog(ctk.CTkToplevel):
    """Generic yes/no confirmation dialog."""

    def __init__(self, master) -> None:
        super().__init__(master)
        self.geometry("380x210")
        self.resizable(False, False)
        self.transient(master)
        self.configure(fg_color=BG_SURFACE)
        self.result: bool = False
        self._build()
        self.update_idletasks()
        self.after(50, self.grab_set)

    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        self._title_label = ctk.CTkLabel(
            self, text="Confirm",
            font=ctk.CTkFont(size=FONT_LG, weight="bold"), text_color=TEXT_PRIMARY,
        )
        self._title_label.grid(row=0, column=0, padx=24, pady=(20, 4), sticky="w")

        self._msg_label = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=FONT_SM),
            text_color=TEXT_SECONDARY, wraplength=312, justify="left",
        )
        self._msg_label.grid(row=1, column=0, padx=24, pady=(4, 0), sticky="w")

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=2, column=0, padx=24, pady=(16, 20), sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(
            btn_frame, text="Cancel",
            fg_color=BG_ELEVATED, hover_color=BG_BORDER, text_color=TEXT_SECONDARY,
            command=self.destroy,
        ).grid(row=0, column=0, padx=(0, 6), sticky="ew")

        ctk.CTkButton(
            btn_frame, text="Remove",
            fg_color=ACCENT_RED, hover_color="#DC2626", text_color="white",
            command=self._on_confirm,
        ).grid(row=0, column=1, padx=(6, 0), sticky="ew")

    def _on_confirm(self) -> None:
        self.result = True
        self.destroy()

    def show(self, title: str, message: str) -> bool:
        self.result = False  # reset before each use so stale state is never returned
        self.title(title)
        self._title_label.configure(text=title)
        self._msg_label.configure(text=message)
        self.wait_window()
        return self.result
