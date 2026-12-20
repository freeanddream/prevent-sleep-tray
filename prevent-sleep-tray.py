#!/usr/bin/env python3
import fcntl
import os
import signal
import subprocess
import sys
from pathlib import Path
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk, GLib

# 리눅스 민트 환경에 맞는 트레이 라이브러리 자동 선택
# Cinnamon 네이티브 XApp.StatusIcon을 최우선으로 사용해
# AyatanaAppIndicator3의 X11 systray 폴백 중복 아이콘 버그를 방지한다.
INDICATOR_TYPE = None
try:
    gi.require_version('XApp', '1.0')
    from gi.repository import XApp
    INDICATOR_TYPE = "xapp"
except Exception:
    try:
        gi.require_version('AyatanaAppIndicator3', '0.1')
        from gi.repository import AyatanaAppIndicator3 as AppIndicator
        INDICATOR_TYPE = "ayatana"
    except Exception:
        try:
            gi.require_version('AppIndicator3', '0.1')
            from gi.repository import AppIndicator3 as AppIndicator
            INDICATOR_TYPE = "appindicator"
        except Exception:
            INDICATOR_TYPE = "statusicon"

LOCK_PATH = Path("/tmp") / f"prevent-sleep-tray-{os.getuid()}.lock"

class PreventSleepTray:
    def __init__(self):
        self.process = None
        self.is_active = False
        self.remaining_seconds = 0
        self.timer_id = None

        self.menu = Gtk.Menu()

        # 상태 표시 항목 (클릭 불가 안내용)
        self.status_item = Gtk.MenuItem(label="상태: 꺼짐 (일반 절전)")
        self.status_item.set_sensitive(False)
        self.menu.append(self.status_item)

        self.menu.append(Gtk.SeparatorMenuItem())

        # 무제한 켜기
        self.item_indefinite = Gtk.MenuItem(label="☕ 절전 방지 켜기 (무제한)")
        self.item_indefinite.connect("activate", lambda _: self.start_inhibit(0))
        self.menu.append(self.item_indefinite)

        # 타이머 서브메뉴
        timer_menu = Gtk.Menu()
        timer_parent = Gtk.MenuItem(label="⏱️ 타이머로 켜기")
        timer_parent.set_submenu(timer_menu)

        for label, mins in [("30분 동안 유지", 30), ("1시간 동안 유지", 60), ("2시간 동안 유지", 120), ("4시간 동안 유지", 240)]:
            item = Gtk.MenuItem(label=label)
            item.connect("activate", lambda _, m=mins: self.start_inhibit(m * 60))
            timer_menu.append(item)

        self.menu.append(timer_parent)

        # 끄기 버튼
        self.item_stop = Gtk.MenuItem(label="💤 절전 방지 끄기")
        self.item_stop.connect("activate", lambda _: self.stop_inhibit())
        self.item_stop.set_sensitive(False)
        self.menu.append(self.item_stop)

        self.menu.append(Gtk.SeparatorMenuItem())

        # 종료 버튼
        item_quit = Gtk.MenuItem(label="프로그램 종료")
        item_quit.connect("activate", self.quit_app)
        self.menu.append(item_quit)

        self.menu.show_all()

        # 트레이 아이콘 생성 (꺼짐: 야간/절전 아이콘, 켜짐: 밝기/활성 아이콘)
        self.icon_off = "weather-clear-night-symbolic"
        self.icon_on = "display-brightness-symbolic"

        if INDICATOR_TYPE == "xapp":
            self.xapp_icon = XApp.StatusIcon()
            self.xapp_icon.set_name("prevent-sleep-tray")
            self.xapp_icon.set_icon_name(self.icon_off)
            self.xapp_icon.set_tooltip_text("절전 모드 방지 (꺼짐)")
            self.xapp_icon.set_primary_menu(self.menu)
            self.xapp_icon.set_secondary_menu(self.menu)
            self.xapp_icon.set_visible(True)
        elif INDICATOR_TYPE in ("ayatana", "appindicator"):
            self.indicator = AppIndicator.Indicator.new(
                "prevent-sleep-tray",
                self.icon_off,
                AppIndicator.IndicatorCategory.APPLICATION_STATUS
            )
            self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
            self.indicator.set_menu(self.menu)
        else:
            self.status_icon = Gtk.StatusIcon()
            self.status_icon.set_from_icon_name(self.icon_off)
            self.status_icon.set_tooltip_text("절전 모드 방지 (꺼짐)")
            self.status_icon.connect("popup-menu", self.on_right_click)
            self.status_icon.connect("activate", self.on_left_click)

    def set_tray_icon(self, icon_name, tooltip):
        if INDICATOR_TYPE == "xapp":
            self.xapp_icon.set_icon_name(icon_name)
            self.xapp_icon.set_tooltip_text(tooltip)
        elif INDICATOR_TYPE in ("ayatana", "appindicator"):
            self.indicator.set_icon_full(icon_name, tooltip)
        else:
            self.status_icon.set_from_icon_name(icon_name)
            self.status_icon.set_tooltip_text(tooltip)

    def on_right_click(self, icon, button, time):
        self.menu.popup(None, None, None, None, button, time)

    def on_left_click(self, icon):
        if self.is_active:
            self.stop_inhibit()
        else:
            self.start_inhibit(0)

    def start_inhibit(self, seconds):
        self.stop_inhibit()
        self.process = subprocess.Popen([
            "systemd-inhibit",
            "--what=idle:sleep:handle-lid-switch",
            "--who=PreventSleepTray",
            "--why=User activated prevent sleep tray",
            "sleep", "infinity"
        ])
        self.is_active = True
        self.item_stop.set_sensitive(True)

        if seconds > 0:
            self.remaining_seconds = seconds
            self.update_timer_label()
            self.timer_id = GLib.timeout_add_seconds(1, self.on_tick)
        else:
            self.remaining_seconds = 0
            self.status_item.set_label("상태: 켜짐 (무제한 차단 중)")
            self.set_tray_icon(self.icon_on, "절전 모드 방지: 켜짐 (무제한)")

    def on_tick(self):
        if not self.is_active:
            return False
        self.remaining_seconds -= 1
        if self.remaining_seconds <= 0:
            self.stop_inhibit()
            return False
        self.update_timer_label()
        return True

    def update_timer_label(self):
        mins, secs = divmod(self.remaining_seconds, 60)
        hours, mins = divmod(mins, 60)
        if hours > 0:
            time_str = f"{hours}시간 {mins:02d}분 {secs:02d}초"
        else:
            time_str = f"{mins:02d}분 {secs:02d}초"
        self.status_item.set_label(f"상태: 켜짐 (남은 시간 {time_str})")
        self.set_tray_icon(self.icon_on, f"절전 모드 방지: 남은 시간 {time_str}")

    def stop_inhibit(self):
        if self.timer_id is not None:
            GLib.source_remove(self.timer_id)
            self.timer_id = None
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self.process.wait()
            self.process = None
        self.is_active = False
        self.remaining_seconds = 0
        self.status_item.set_label("상태: 꺼짐 (일반 절전)")
        self.item_stop.set_sensitive(False)
        self.set_tray_icon(self.icon_off, "절전 모드 방지 (꺼짐)")

    def quit_app(self, _=None):
        self.stop_inhibit()
        Gtk.main_quit()


def acquire_single_instance_lock():
    lock_file = open(LOCK_PATH, "w")
    try:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("prevent-sleep-tray가 이미 실행 중입니다.", file=sys.stderr)
        sys.exit(0)
    return lock_file


if __name__ == "__main__":
    _lock = acquire_single_instance_lock()
    app = PreventSleepTray()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (app.quit_app(), False)[1])
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, lambda: (app.quit_app(), False)[1])
    if "--start" in sys.argv[1:]:
        app.start_inhibit(0)
    Gtk.main()
