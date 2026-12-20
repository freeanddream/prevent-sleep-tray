# Prevent Sleep Tray (리눅스 민트 / 데스크톱 절전 방지 트레이)

시스템 트레이에서 절전 모드 방지(카페인 기능)를 간편하게 켜고 끌 수 있는 경량 Python GTK3 트레이 애플리케이션입니다. `systemd-inhibit`를 사용하여 화면 보호기·절전·노트북 덮개 닫힘(`idle:sleep:handle-lid-switch`)을 차단합니다.

## 주요 기능

- **무제한 절전 방지**: 수동으로 끌 때까지 시스템 절전을 차단합니다.
- **타이머 모드**: 30분 / 1시간 / 2시간 / 4시간 동안만 절전 방지를 유지하고 자동 해제합니다.
- **남은 시간 표시**: 트레이 툴팁과 메뉴에서 남은 시간을 실시간으로 확인할 수 있습니다.
- **Cinnamon 네이티브 트레이 지원**: Linux Mint Cinnamon 환경에서 `XApp.StatusIcon`을 우선 사용해 중복 아이콘 버그를 방지하며, `AyatanaAppIndicator3` / `AppIndicator3` / `Gtk.StatusIcon` 폴백을 지원합니다.
- **단일 인스턴스 보장**: 파일 락을 사용해 중복 실행을 방지합니다.

## 요구 사항

Ubuntu / Linux Mint 기준:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-xapp-1.0
```

> Cinnamon 외 환경에서는 `gir1.2-ayatanaappindicator3-0.1` 등을 사용할 수 있습니다.

## 설치 및 실행

```bash
git clone https://github.com/freeanddream/prevent-sleep-tray.git
cd prevent-sleep-tray
chmod +x install.sh
./install.sh
```

설치 후 바로 실행하거나, 로그인 시 자동 시작됩니다.

```bash
~/.local/bin/prevent-sleep-tray.py &
```

실행 시 곧바로 절전 방지를 켜려면 `--start` 옵션을 붙입니다:

```bash
~/.local/bin/prevent-sleep-tray.py --start &
```

## 라이선스

[MIT License](LICENSE)
