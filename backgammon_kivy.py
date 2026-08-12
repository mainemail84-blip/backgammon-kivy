# -*- coding: utf-8 -*-
"""
تخته نرد با Kivy
Backgammon Game using Kivy
"""

from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.graphics import Color, Rectangle, Ellipse, Line, Triangle
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.properties import NumericProperty, ListProperty, ObjectProperty
import random
import math

# رنگ‌ها
BOARD_COLOR = (0.55, 0.35, 0.2, 1)       # قهوه‌ای تخته
POINT_LIGHT = (0.85, 0.75, 0.55, 1)      # نقطه روشن
POINT_DARK = (0.45, 0.25, 0.15, 1)       # نقطه تیره
WHITE_CHECKER = (0.95, 0.95, 0.9, 1)
BLACK_CHECKER = (0.15, 0.15, 0.15, 1)
BAR_COLOR = (0.35, 0.2, 0.1, 1)
HIGHLIGHT = (0.2, 0.8, 0.3, 0.6)
SELECTED = (1, 0.8, 0.1, 0.7)


class Checker(Widget):
    """یک مهره"""
    color = ListProperty([1, 1, 1, 1])
    point = NumericProperty(0)  # شماره نقطه (1-24) یا 0=بار سفید، 25=بار سیاه، -1=خارج

    def __init__(self, is_white=True, **kwargs):
        super().__init__(**kwargs)
        self.is_white = is_white
        self.color = WHITE_CHECKER if is_white else BLACK_CHECKER
        self.size_hint = (None, None)
        self.size = (36, 36)
        self.bind(pos=self.update_canvas, size=self.update_canvas, color=self.update_canvas)
        self.update_canvas()

    def update_canvas(self, *args):
        self.canvas.clear()
        with self.canvas:
            Color(*self.color)
            Ellipse(pos=self.pos, size=self.size)
            # حاشیه
            Color(0.1, 0.1, 0.1, 0.8)
            Line(ellipse=(self.x, self.y, self.width, self.height), width=1.5)


class Point(Widget):
    """یک خانه (نقطه) روی تخته"""
    def __init__(self, number, is_top=True, is_light=True, **kwargs):
        super().__init__(**kwargs)
        self.number = number
        self.is_top = is_top
        self.is_light = is_light
        self.size_hint = (None, None)
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*(POINT_LIGHT if self.is_light else POINT_DARK))
            # مثلث
            if self.is_top:
                # رأس رو به پایین
                Triangle(points=[
                    self.x, self.top,
                    self.x + self.width, self.top,
                    self.x + self.width / 2, self.y
                ])
            else:
                # رأس رو به بالا
                Triangle(points=[
                    self.x, self.y,
                    self.x + self.width, self.y,
                    self.x + self.width / 2, self.top
                ])


class BackgammonBoard(FloatLayout):
    """تخته اصلی بازی"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.points = {}          # number -> Point widget
        self.checkers = []        # لیست همه مهره‌ها
        self.board_state = {}     # number -> list of Checker (from bottom to top)
        self.bar_white = []       # مهره‌های سفید روی بار
        self.bar_black = []
        self.off_white = []
        self.off_black = []
        self.selected_checker = None
        self.selected_point = None
        self.dice = [0, 0]
        self.available_moves = []  # لیست تاس‌های باقی‌مانده
        self.current_player = 'white'  # white moves from 24 toward 1
        self.game_over = False
        self.message = "نوبت سفید - تاس بریزید"

        # ابعاد
        self.board_padding = 20
        self.bar_width = 50
        self.point_width = 0
        self.point_height = 0

        Window.bind(on_resize=self.on_window_resize)
        Clock.schedule_once(self.setup_board, 0.1)

    def on_window_resize(self, *args):
        Clock.schedule_once(self.relayout, 0.05)

    def setup_board(self, *args):
        self.clear_widgets()
        self.canvas.before.clear()
        self.draw_background()
        self.create_points()
        self.init_checkers()
        self.relayout()
        self.create_ui()

    def draw_background(self):
        with self.canvas.before:
            Color(*BOARD_COLOR)
            Rectangle(pos=self.pos, size=self.size)

    def create_points(self):
        # نقاط 1 تا 24
        # پایین (بازیکن سفید خانه می‌کند): 1-12 از راست به چپ
        # بالا: 13-24 از چپ به راست
        for i in range(1, 25):
            is_top = i >= 13
            is_light = (i % 2 == 1) if not is_top else (i % 2 == 0)
            p = Point(i, is_top=is_top, is_light=is_light)
            self.points[i] = p
            self.add_widget(p)
            self.board_state[i] = []

    def init_checkers(self):
        # چیدمان استاندارد
        # سفید: 2 روی 24، 5 روی 13، 3 روی 8، 5 روی 6
        # سیاه: 2 روی 1، 5 روی 12، 3 روی 17، 5 روی 19
        setup = {
            24: ('white', 2),
            13: ('white', 5),
            8:  ('white', 3),
            6:  ('white', 5),
            1:  ('black', 2),
            12: ('black', 5),
            17: ('black', 3),
            19: ('black', 5),
        }
        for point_num, (color, count) in setup.items():
            for _ in range(count):
                c = Checker(is_white=(color == 'white'))
                c.point = point_num
                self.checkers.append(c)
                self.board_state[point_num].append(c)
                self.add_widget(c)

    def create_ui(self):
        # دکمه تاس
        self.roll_btn = Button(
            text="تاس بریز",
            size_hint=(None, None),
            size=(140, 50),
            pos_hint={'center_x': 0.5, 'y': 0.02},
            background_color=(0.2, 0.6, 0.3, 1),
            font_name='Roboto',
            font_size=18
        )
        self.roll_btn.bind(on_press=self.roll_dice)
        self.add_widget(self.roll_btn)

        # برچسب پیام
        self.msg_label = Label(
            text=self.message,
            size_hint=(None, None),
            size=(400, 40),
            pos_hint={'center_x': 0.5, 'top': 0.98},
            font_size=18,
            color=(1, 1, 1, 1),
            bold=True
        )
        self.add_widget(self.msg_label)

        # برچسب تاس
        self.dice_label = Label(
            text="تاس: - -",
            size_hint=(None, None),
            size=(200, 40),
            pos_hint={'center_x': 0.5, 'y': 0.08},
            font_size=22,
            color=(1, 0.9, 0.3, 1)
        )
        self.add_widget(self.dice_label)

        # دکمه ریست
        self.reset_btn = Button(
            text="شروع مجدد",
            size_hint=(None, None),
            size=(120, 40),
            pos_hint={'right': 0.98, 'top': 0.98},
            background_color=(0.7, 0.3, 0.2, 1),
            font_size=14
        )
        self.reset_btn.bind(on_press=self.reset_game)
        self.add_widget(self.reset_btn)

    def relayout(self, *args):
        w, h = self.size
        if w < 100 or h < 100:
            return

        pad = self.board_padding
        bar_w = self.bar_width
        usable_w = w - 2 * pad - bar_w
        self.point_width = usable_w / 12
        self.point_height = (h - 2 * pad) * 0.42

        # نقاط پایین: 1 تا 12 از راست به چپ
        for i in range(1, 13):
            p = self.points[i]
            # از راست: نقطه 1 در سمت راست
            idx = 12 - i  # 0 برای نقطه 1
            if i <= 6:
                x = pad + bar_w + (6 + (6 - i)) * self.point_width
            else:
                x = pad + (12 - i) * self.point_width
            y = pad
            p.pos = (x, y)
            p.size = (self.point_width - 2, self.point_height)

        # نقاط بالا: 13 تا 24 از چپ به راست
        for i in range(13, 25):
            p = self.points[i]
            if i <= 18:
                x = pad + (i - 13) * self.point_width
            else:
                x = pad + bar_w + (i - 19 + 6) * self.point_width
            y = h - pad - self.point_height
            p.pos = (x, y)
            p.size = (self.point_width - 2, self.point_height)

        # بار
        self.bar_x = pad + 6 * self.point_width
        self.bar_y = pad
        self.bar_h = h - 2 * pad

        self.position_all_checkers()
        self.draw_bar()

    def draw_bar(self):
        # بار را با canvas می‌کشیم
        with self.canvas.before:
            Color(*BAR_COLOR)
            Rectangle(pos=(self.bar_x, self.bar_y), size=(self.bar_width, self.bar_h))

    def position_all_checkers(self):
        # موقعیت مهره‌ها روی نقاط
        for num, checkers in self.board_state.items():
            p = self.points[num]
            is_top = num >= 13
            for i, c in enumerate(checkers):
                cx = p.x + (p.width - c.width) / 2
                if is_top:
                    # از بالا به پایین
                    cy = p.top - (i + 1) * (c.height * 0.85)
                else:
                    # از پایین به بالا
                    cy = p.y + i * (c.height * 0.85)
                c.pos = (cx, cy)
                c.point = num

        # بار سفید (بالا)
        for i, c in enumerate(self.bar_white):
            c.pos = (self.bar_x + (self.bar_width - c.width) / 2,
                     self.bar_y + self.bar_h / 2 + 20 + i * 28)
            c.point = 0

        # بار سیاه (پایین)
        for i, c in enumerate(self.bar_black):
            c.pos = (self.bar_x + (self.bar_width - c.width) / 2,
                     self.bar_y + self.bar_h / 2 - 50 - i * 28)
            c.point = 25

        # خارج‌شده‌ها (ساده در گوشه)
        for i, c in enumerate(self.off_white):
            c.pos = (10, 10 + i * 20)
            c.point = -1
        for i, c in enumerate(self.off_black):
            c.pos = (self.width - 50, 10 + i * 20)
            c.point = -1

    def roll_dice(self, *args):
        if self.game_over:
            return
        if self.available_moves:
            self.message = "اول حرکات باقی‌مانده را انجام دهید"
            self.msg_label.text = self.message
            return

        self.dice = [random.randint(1, 6), random.randint(1, 6)]
        if self.dice[0] == self.dice[1]:
            self.available_moves = [self.dice[0]] * 4
        else:
            self.available_moves = list(self.dice)

        self.dice_label.text = f"تاس: {self.dice[0]}  {self.dice[1]}"
        self.message = f"نوبت {'سفید' if self.current_player == 'white' else 'سیاه'} - حرکت کنید"
        self.msg_label.text = self.message
        self.selected_checker = None
        self.selected_point = None

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        # کلیک روی مهره یا نقطه
        if self.available_moves:
            # اول چک کنیم روی بار کلیک شده؟
            if self.bar_x <= touch.x <= self.bar_x + self.bar_width:
                if self.current_player == 'white' and self.bar_white:
                    self.select_from_bar('white')
                    return True
                elif self.current_player == 'black' and self.bar_black:
                    self.select_from_bar('black')
                    return True

            # پیدا کردن نقطه کلیک‌شده
            clicked_point = None
            for num, p in self.points.items():
                if p.collide_point(*touch.pos):
                    clicked_point = num
                    break

            if clicked_point is not None:
                self.handle_point_click(clicked_point)
                return True

        return super().on_touch_down(touch)

    def select_from_bar(self, color):
        if color == 'white' and self.bar_white:
            self.selected_checker = self.bar_white[-1]
            self.selected_point = 0
            self.message = "مهره از بار انتخاب شد - نقطه مقصد را بزنید"
            self.msg_label.text = self.message
        elif color == 'black' and self.bar_black:
            self.selected_checker = self.bar_black[-1]
            self.selected_point = 25
            self.message = "مهره از بار انتخاب شد - نقطه مقصد را بزنید"
            self.msg_label.text = self.message

    def handle_point_click(self, point_num):
        is_white = self.current_player == 'white'
        checkers_on_point = self.board_state.get(point_num, [])

        # اگر مهره‌ای انتخاب نشده
        if self.selected_checker is None:
            # باید مهره خودی روی این نقطه باشد
            if not checkers_on_point:
                return
            top = checkers_on_point[-1]
            if top.is_white != is_white:
                self.message = "این مهره مال شما نیست"
                self.msg_label.text = self.message
                return
            # اگر روی بار مهره داریم، باید اول آن‌ها را وارد کنیم
            if is_white and self.bar_white:
                self.message = "اول مهره‌های روی بار را وارد کنید"
                self.msg_label.text = self.message
                return
            if not is_white and self.bar_black:
                self.message = "اول مهره‌های روی بار را وارد کنید"
                self.msg_label.text = self.message
                return

            self.selected_checker = top
            self.selected_point = point_num
            self.message = f"مهره از نقطه {point_num} انتخاب شد"
            self.msg_label.text = self.message
            return

        # مهره انتخاب شده → سعی در حرکت
        self.try_move(self.selected_point, point_num)

    def try_move(self, from_point, to_point):
        is_white = self.current_player == 'white'
        dice_left = self.available_moves[:]

        # محاسبه فاصله
        if from_point == 0:  # از بار سفید
            distance = 25 - to_point  # وارد شدن به 24..19
            if not (19 <= to_point <= 24):
                self.message = "ورود از بار فقط به خانه ۲۴ تا ۱۹"
                self.msg_label.text = self.message
                self.selected_checker = None
                return
        elif from_point == 25:  # از بار سیاه
            distance = to_point  # وارد شدن به 1..6
            if not (1 <= to_point <= 6):
                self.message = "ورود از بار فقط به خانه ۱ تا ۶"
                self.msg_label.text = self.message
                self.selected_checker = None
                return
        else:
            if is_white:
                distance = from_point - to_point
            else:
                distance = to_point - from_point

        if distance <= 0 or distance not in dice_left:
            # چک کردن bearing off
            if self.can_bear_off(is_white, from_point, distance):
                self.do_bear_off(from_point, distance)
                return
            self.message = "حرکت نامعتبر (فاصله با تاس مطابقت ندارد)"
            self.msg_label.text = self.message
            self.selected_checker = None
            return

        # چک کردن مقصد خالی یا قابل زدن
        target_checkers = self.board_state.get(to_point, [])
        if target_checkers:
            top = target_checkers[-1]
            if top.is_white == is_white:
                # مال خودمان - OK
                pass
            elif len(target_checkers) == 1:
                # زدن مهره حریف
                pass
            else:
                self.message = "نقطه مسدود است"
                self.msg_label.text = self.message
                self.selected_checker = None
                return

        # انجام حرکت
        self.do_move(from_point, to_point, distance)

    def can_bear_off(self, is_white, from_point, distance):
        # آیا همه مهره‌ها در خانه هستند؟
        if is_white:
            home = range(1, 7)
            for p in range(7, 25):
                if any(c.is_white for c in self.board_state.get(p, [])):
                    return False
            if self.bar_white:
                return False
            # فاصله باید دقیقاً یا بیشتر از نقطه باشد (برای بالاترین)
            if from_point not in home:
                return False
            if distance == from_point:
                return True
            # اگر تاس بزرگ‌تر و این بالاترین مهره باشد
            highest = max((p for p in home if any(c.is_white for c in self.board_state.get(p, []))), default=0)
            return from_point == highest and distance > from_point
        else:
            home = range(19, 25)
            for p in range(1, 19):
                if any(not c.is_white for c in self.board_state.get(p, [])):
                    return False
            if self.bar_black:
                return False
            if from_point not in home:
                return False
            need = 25 - from_point
            if distance == need:
                return True
            highest = min((p for p in home if any(not c.is_white for c in self.board_state.get(p, []))), default=25)
            return from_point == highest and distance > need

    def do_bear_off(self, from_point, distance):
        is_white = self.current_player == 'white'
        checkers = self.board_state[from_point]
        if not checkers:
            return
        c = checkers.pop()
        if is_white:
            self.off_white.append(c)
        else:
            self.off_black.append(c)
        c.point = -1

        # حذف تاس
        if distance in self.available_moves:
            self.available_moves.remove(distance)
        else:
            # تاس بزرگ‌تر
            self.available_moves.remove(max(self.available_moves))

        self.selected_checker = None
        self.position_all_checkers()
        self.check_end_turn()
        self.check_win()

    def do_move(self, from_point, to_point, distance):
        is_white = self.current_player == 'white'

        # برداشتن از مبدأ
        if from_point == 0:
            c = self.bar_white.pop()
        elif from_point == 25:
            c = self.bar_black.pop()
        else:
            c = self.board_state[from_point].pop()

        # زدن مهره حریف
        target = self.board_state.get(to_point, [])
        if target and target[-1].is_white != is_white and len(target) == 1:
            hit = target.pop()
            if hit.is_white:
                self.bar_white.append(hit)
            else:
                self.bar_black.append(hit)

        # گذاشتن در مقصد
        self.board_state[to_point].append(c)
        c.point = to_point

        # حذف تاس
        self.available_moves.remove(distance)

        self.selected_checker = None
        self.position_all_checkers()
        self.check_end_turn()
        self.check_win()

    def check_end_turn(self):
        if not self.available_moves:
            self.current_player = 'black' if self.current_player == 'white' else 'white'
            self.message = f"نوبت {'سفید' if self.current_player == 'white' else 'سیاه'} - تاس بریزید"
            self.msg_label.text = self.message
            self.dice_label.text = "تاس: - -"
        else:
            self.message = f"حرکات باقی‌مانده: {self.available_moves}"
            self.msg_label.text = self.message

    def check_win(self):
        if len(self.off_white) == 15:
            self.game_over = True
            self.message = "🎉 سفید برنده شد!"
            self.msg_label.text = self.message
        elif len(self.off_black) == 15:
            self.game_over = True
            self.message = "🎉 سیاه برنده شد!"
            self.msg_label.text = self.message

    def reset_game(self, *args):
        # پاک کردن همه
        for c in self.checkers:
            self.remove_widget(c)
        self.checkers.clear()
        self.bar_white.clear()
        self.bar_black.clear()
        self.off_white.clear()
        self.off_black.clear()
        for p in self.board_state:
            self.board_state[p] = []

        self.current_player = 'white'
        self.available_moves = []
        self.dice = [0, 0]
        self.game_over = False
        self.selected_checker = None
        self.message = "نوبت سفید - تاس بریزید"
        self.msg_label.text = self.message
        self.dice_label.text = "تاس: - -"

        self.init_checkers()
        self.position_all_checkers()


class BackgammonApp(App):
    def build(self):
        self.title = "تخته نرد | Backgammon"
        Window.clearcolor = (0.15, 0.1, 0.05, 1)
        Window.size = (900, 700)
        return BackgammonBoard()


if __name__ == '__main__':
    BackgammonApp().run()
