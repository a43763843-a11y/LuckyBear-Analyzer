# LuckyBear Analyzer PRO — Android-friendly Kivy application
# Records user-entered slot results and calculates descriptive statistics only.
# It does not connect to, control, or predict any casino game.
# Build validation: Android packaging uses the repository's GitHub Actions workflow.

import csv
import os
import sqlite3
from datetime import datetime

from kivy.app import App
from kivy.metrics import dp
from kivy.utils import get_color_from_hex
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup

BG = "#101216"
PANEL = "#1B2028"
GOLD = "#D9AD55"
TEXT = "#F2F2F2"
MUTED = "#AAB2BD"


def money(value):
    return f"{value:,.2f}".replace(",", " ")


class LuckyBearAnalyzer(App):
    def build(self):
        self.title = "LuckyBear Analyzer PRO"
        self.db_path = os.path.join(self.user_data_dir, "luckybear.db")
        self.init_db()

        root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(9))
        root.canvas.before.clear()
        with root.canvas.before:
            from kivy.graphics import Color, Rectangle
            Color(*get_color_from_hex(BG))
            self.bg_rect = Rectangle(pos=root.pos, size=root.size)
        root.bind(pos=self._update_bg, size=self._update_bg)

        header = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(68), spacing=dp(2))
        title = Label(text="[b]LUCKYBEAR ANALYZER PRO[/b]", markup=True,
                      color=get_color_from_hex(GOLD), font_size="21sp")
        subtitle = Label(text="Учёт результатов • статистика • контроль бюджета",
                         color=get_color_from_hex(MUTED), font_size="12sp")
        header.add_widget(title)
        header.add_widget(subtitle)
        root.add_widget(header)

        form = GridLayout(cols=2, spacing=dp(7), size_hint_y=None, height=dp(154))
        self.game_input = self.make_input("Название слота (необязательно)")
        self.bet_input = self.make_input("Ставка", "float")
        self.payout_input = self.make_input("Выплата (0 = проигрыш)", "float")
        form.add_widget(self.field("Игра / слот")); form.add_widget(self.game_input)
        form.add_widget(self.field("Ставка")); form.add_widget(self.bet_input)
        form.add_widget(self.field("Выплата")); form.add_widget(self.payout_input)
        root.add_widget(form)

        actions = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(94))
        self.add_button = self.make_button("Добавить результат", self.add_spin, GOLD)
        actions.add_widget(self.add_button)
        actions.add_widget(self.make_button("Обновить анализ", self.refresh))
        actions.add_widget(self.make_button("Экспорт CSV", self.export_csv))
        actions.add_widget(self.make_button("Очистить историю", self.confirm_clear))
        root.add_widget(actions)

        self.status = Label(text="Готово к записи результатов", color=get_color_from_hex(MUTED),
                            size_hint_y=None, height=dp(28), font_size="12sp")
        root.add_widget(self.status)

        self.report = Label(text="", markup=True, color=get_color_from_hex(TEXT),
                            size_hint_y=None, halign="left", valign="top", padding=(dp(10), dp(10)))
        self.report.bind(texture_size=self._report_size, width=self._report_width)
        scroll = ScrollView(do_scroll_x=False, bar_width=dp(4))
        scroll.add_widget(self.report)
        root.add_widget(scroll)

        footer = Label(text="Статистика описывает только введённые данные. Она не предсказывает следующий спин.",
                       color=get_color_from_hex(MUTED), font_size="10sp",
                       size_hint_y=None, height=dp(32))
        root.add_widget(footer)
        self.refresh()
        return root

    def _update_bg(self, widget, *_):
        self.bg_rect.pos = widget.pos
        self.bg_rect.size = widget.size

    def _report_size(self, instance, size):
        instance.height = size[1]

    def _report_width(self, instance, width):
        instance.text_size = (max(0, width - dp(20)), None)

    def make_input(self, hint, input_filter=None):
        field = TextInput(hint_text=hint, multiline=False, input_filter=input_filter,
                          size_hint_y=None, height=dp(44), padding=(dp(9), dp(11)),
                          background_color=get_color_from_hex(PANEL),
                          foreground_color=get_color_from_hex(TEXT),
                          hint_text_color=get_color_from_hex(MUTED), cursor_color=get_color_from_hex(GOLD))
        return field

    def field(self, text):
        return Label(text=text, color=get_color_from_hex(TEXT), font_size="13sp", halign="left")

    def make_button(self, text, callback, color=None):
        btn = Button(text=text, font_size="13sp", background_normal="",
                     background_color=get_color_from_hex(color or PANEL),
                     color=get_color_from_hex("#171717" if color else TEXT))
        btn.bind(on_release=callback)
        return btn

    def init_db(self):
        with sqlite3.connect(self.db_path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS spins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                game TEXT NOT NULL,
                bet REAL NOT NULL,
                payout REAL NOT NULL
            )""")

    def rows(self):
        with sqlite3.connect(self.db_path) as db:
            return db.execute("SELECT created_at, game, bet, payout FROM spins ORDER BY id").fetchall()

    def popup(self, title, message):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text=message, color=get_color_from_hex(TEXT)))
        close = self.make_button("Закрыть", lambda *_: win.dismiss(), GOLD)
        box.add_widget(close)
        win = Popup(title=title, content=box, size_hint=(0.88, 0.42),
                    title_color=get_color_from_hex(GOLD), separator_color=get_color_from_hex(GOLD))
        win.open()

    def add_spin(self, *_):
        try:
            bet = float(self.bet_input.text.strip().replace(",", "."))
            payout = float(self.payout_input.text.strip().replace(",", "."))
            if bet <= 0 or payout < 0:
                raise ValueError
        except ValueError:
            self.popup("Проверьте данные", "Ставка должна быть больше нуля, выплата — не меньше нуля.")
            return
        game = self.game_input.text.strip() or "Не указано"
        stamp = datetime.now().isoformat(timespec="seconds")
        with sqlite3.connect(self.db_path) as db:
            db.execute("INSERT INTO spins(created_at, game, bet, payout) VALUES(?,?,?,?)",
                       (stamp, game, bet, payout))
        self.bet_input.text = ""
        self.payout_input.text = ""
        self.status.text = "Результат сохранён. Статистика обновлена автоматически."
        self.refresh()

    def refresh(self, *_):
        data = self.rows()
        if not data:
            self.report.text = "[b]ОБЗОР[/b]\nПока нет записанных вращений.\n\nВведите слот, ставку и фактическую выплату."
            return
        n = len(data)
        bets = sum(r[2] for r in data)
        payouts = sum(r[3] for r in data)
        net = payouts - bets
        rtp = payouts / bets * 100 if bets else 0
        any_pay = sum(1 for r in data if r[3] > 0)
        profitable = sum(1 for r in data if r[3] > r[2])
        streak = longest = 0
        for r in data:
            if r[3] < r[2]:
                streak += 1
                longest = max(longest, streak)
            else:
                streak = 0
        games = sorted(set(r[1] for r in data))
        recent = data[-8:][::-1]
        recent_text = "\n".join(f"{r[0][5:16]} • {r[1]} • ставка {money(r[2])} → выплата {money(r[3])}" for r in recent)
        alert = "[color=E6A34A]Внимание: серия неудачных результатов. Сделайте паузу и не увеличивайте ставку для отыгрыша.[/color]\n\n" if streak >= 5 else ""
        result_color = "66D19E" if net >= 0 else "F08A8A"
        self.report.text = (
            f"{alert}[b][color=D9AD55]ОБЩАЯ СТАТИСТИКА[/color][/b]\n"
            f"Записей: {n}    Слотов: {len(games)}\n"
            f"Всего поставлено: {money(bets)}\nВсего выплачено: {money(payouts)}\n"
            f"Финансовый результат: [color={result_color}]{money(net)}[/color]\n\n"
            f"[b][color=D9AD55]ПОКАЗАТЕЛИ[/color][/b]\n"
            f"Фактический RTP записей: {rtp:.2f}%\n"
            f"Вращений с выплатой выше ставки: {profitable} ({profitable/n*100:.1f}%)\n"
            f"Вращений с любой выплатой: {any_pay} ({any_pay/n*100:.1f}%)\n"
            f"Текущая серия проигрышных вращений: {streak}\n"
            f"Самая длинная серия: {longest}\n\n"
            f"[b][color=D9AD55]ПОСЛЕДНИЕ РЕЗУЛЬТАТЫ[/color][/b]\n{recent_text}\n\n"
            "[i]RTP здесь — отношение суммы выплат к сумме ставок в вашей записи. Прошлые результаты не меняют вероятность будущего вращения.[/i]"
        )

    def export_csv(self, *_):
        try:
            path = os.path.join(self.user_data_dir, "LuckyBear_history.csv")
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow(["Дата и время", "Слот", "Ставка", "Выплата"])
                writer.writerows(self.rows())
            self.popup("Экспорт завершён", f"История сохранена в файле:\n{path}")
        except OSError as exc:
            self.popup("Ошибка экспорта", str(exc))

    def confirm_clear(self, *_):
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text="Удалить всю историю вращений? Это действие нельзя отменить.",
                             color=get_color_from_hex(TEXT)))
        actions = GridLayout(cols=2, spacing=dp(8), size_hint_y=None, height=dp(44))
        win = Popup(title="Подтверждение", content=box, size_hint=(0.88, 0.36))
        cancel = self.make_button("Отмена", lambda *_: win.dismiss())
        delete = self.make_button("Удалить", lambda *_: self.clear_history(win), "#A94442")
        actions.add_widget(cancel); actions.add_widget(delete); box.add_widget(actions)
        win.open()

    def clear_history(self, win):
        with sqlite3.connect(self.db_path) as db:
            db.execute("DELETE FROM spins")
        win.dismiss()
        self.status.text = "История очищена."
        self.refresh()


if __name__ == "__main__":
    LuckyBearAnalyzer().run()
