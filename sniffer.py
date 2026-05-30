# ============================================================
# EMBEDDED NETWORK SNIFFER - FINAL v8
# ONE file, ONE version, clean and working
# ============================================================

import socket
import threading
import logging
import datetime
import random
import time
import os
from collections import defaultdict

from dnslib import DNSRecord
from dnslib.server import DNSServer, BaseResolver

from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich.console import Group
from rich.rule import Rule
from rich import box

# ============================================================
# SILENCE DNSLIB
# ============================================================

import dnslib.server as _dnslib_server

class _SilentDNSHandler(_dnslib_server.DNSHandler):
    def log_request(self, *a):   pass
    def log_reply(self, *a):     pass
    def log_truncated(self, *a): pass
    def log_error(self, *a):     pass

_dnslib_server.DNSHandler = _SilentDNSHandler
logging.disable(logging.CRITICAL)

# ============================================================
# CATPPUCCIN MOCHA
# ============================================================

class Mocha:
    OVERLAY  = "#6C7086"
    TEXT     = "#CDD6F4"
    SUBTEXT  = "#A6ADC8"
    RED      = "#F38BA8"
    PINK     = "#F5C2E7"
    MAUVE    = "#CBA6F7"
    PEACH    = "#FAB387"
    YELLOW   = "#F9E2AF"
    GREEN    = "#A6E3A1"
    TEAL     = "#94E2D5"
    SKY      = "#89DCEB"
    BLUE     = "#89B4FA"
    LAVENDER = "#B4BEFE"

# Border styles using RICH NAMED COLORS
# (hex codes don't always work for borders)
BORDER_MAIN    = Mocha.LAVENDER     # header
BORDER_WARM    = Mocha.PEACH  # devices + activity
BORDER_DEFAULT = Mocha.LAVENDER  # everything else

# ============================================================
# NERD FONT ICONS
# ============================================================

class Icon:
    RADAR     = ""
    NETWORK   = "󰚰"
    SHIELD    = ""
    LAPTOP    = ""
    PHONE     = ""
    WIFI      = ""
    CLOCK     = ""
    CHART     = ""
    ALERT     = ""
    DNS       = "󰇖"
    FORWARD   = ""
    CAUGHT    = "󱄑"
    DOT_ON    = ""
    DOT_OFF   = ""
    AWAY      = ""
    EYE       = ""
    INSTAGRAM = ""
    YOUTUBE   = ""
    FACEBOOK  = ""
    TIKTOK    = "󰔁"
    TWITTER   = ""
    SNAPCHAT  = ""
    PINTEREST = ""
    SEP       = "│"   # separator for inline display

# ============================================================
# PLATFORM CONFIG
# ============================================================

PLATFORM_CONFIG = {
    'Instagram': (Icon.INSTAGRAM, f'bold {Mocha.PINK}'),
    'TikTok':    (Icon.TIKTOK,    f'bold {Mocha.SKY}'),
    'YouTube':   (Icon.YOUTUBE,   f'bold {Mocha.RED}'),
    'Facebook':  (Icon.FACEBOOK,  f'bold {Mocha.BLUE}'),
    'Twitter/X': (Icon.TWITTER,   f'bold {Mocha.LAVENDER}'),
    'Snapchat':  (Icon.SNAPCHAT,  f'bold {Mocha.YELLOW}'),
    'Pinterest': (Icon.PINTEREST, f'bold {Mocha.PEACH}'),
}

# ============================================================
# CONSOLE
# ============================================================

console = Console()

# ============================================================
# CONFIGURATION
# ============================================================

OUR_IP   = "192.168.8.138"
DNS_PORT = 53

UPSTREAM_DNS_SERVERS = [
    "8.8.8.8",
    "8.8.4.4",
    "1.1.1.1",
    "192.168.8.1",
]

AWAY_TIMEOUT    = 30
OFFLINE_TIMEOUT = 60

KNOWN_DEVICES = {
    "192.168.8.139": {
        "name":  "Nathezek A06",
        "icon":  Icon.PHONE,
        "color": Mocha.SKY,
    },
    "192.168.8.128": {
        "name":  "Galaxy A04e",
        "icon":  Icon.PHONE,
        "color": Mocha.MAUVE,
    },
    "192.168.8.137": {
        "name":  "Tecno",
        "icon":  Icon.PHONE,
        "color": Mocha.PEACH,
    },
    "192.168.8.138": {
        "name":  "sudolinux",
        "icon":  Icon.LAPTOP,
        "color": Mocha.GREEN,
    },
}

def get_device_display(ip):
    if ip in KNOWN_DEVICES:
        d = KNOWN_DEVICES[ip]
        return f"{d['icon']} {d['name']}"
    return f"{Icon.PHONE} {ip}"

def get_device_color(ip):
    if ip in KNOWN_DEVICES:
        return KNOWN_DEVICES[ip]['color']
    return Mocha.TEXT

# ============================================================
# SOCIAL MEDIA DOMAINS
# ============================================================

SOCIAL_MEDIA_ROOTS = {
    'instagram.com':             'Instagram',
    'cdninstagram.com':          'Instagram',
    'scontent.cdninstagram.com': 'Instagram',

    'tiktok.com':                'TikTok',
    'tiktokcdn.com':             'TikTok',
    'tiktokv.com':               'TikTok',
    'tiktokcdn-us.com':          'TikTok',
    'musical.ly':                'TikTok',
    'byteoversea.com':           'TikTok',
    'ibytedtos.com':             'TikTok',
    'byteimg.com':               'TikTok',
    'bytedance.com':             'TikTok',
    'sgsnssdk.com':              'TikTok',
    'muscdn.com':                'TikTok',

    'youtube.com':               'YouTube',
    'youtu.be':                  'YouTube',
    'googlevideo.com':           'YouTube',
    'ytimg.com':                 'YouTube',
    'yt3.ggpht.com':             'YouTube',
    'yt3.googleusercontent.com': 'YouTube',
    'youtubei.googleapis.com':   'YouTube',

    'facebook.com':              'Facebook',
    'fbcdn.net':                 'Facebook',
    'facebook.net':              'Facebook',
    'fb.com':                    'Facebook',

    'twitter.com':               'Twitter/X',
    'x.com':                     'Twitter/X',
    'twimg.com':                 'Twitter/X',

    'snapchat.com':              'Snapchat',
    'snap.com':                  'Snapchat',
    'sc-cdn.net':                'Snapchat',
    'snapkit.com':               'Snapchat',

    'pinterest.com':             'Pinterest',
    'pinimg.com':                'Pinterest',
}

# ============================================================
# COMEDY MESSAGES
# ============================================================

COMEDY_MESSAGES = {
    'Instagram': [
        "Stalking someone's story 👀",
        "Checking if post got likes 😬",
        "Reels > paying attention 🎭",
        "Comparing life to influencers 😔",
        "Another reel hole 🕳️",
    ],
    'TikTok': [
        "Brain has left the building 🧠💨",
        "TikTok dimension entered ⏳",
        "Attention span: 0.3 seconds 📉",
        "For You Page: forever 🌀",
        "'One more video' × 47 🔁",
    ],
    'YouTube': [
        "'Study with me' not studying 📚",
        "One video → 3 hours ⏰",
        "Educational content... sure 🤥",
        "Auto-play took control 🤖",
        "Rabbit hole again 🐇",
    ],
    'Facebook': [
        "Arguing with strangers 🗣️",
        "Reading fake news 📰",
        "Liking posts from 2019 👍",
        "Someone's uncle is typing ⌨️",
        "Farmville calling 🌾",
    ],
    'Twitter/X': [
        "Mad at strangers online 😤",
        "Doomscrolling 📜",
        "Ratio-ing opinions 📊",
    ],
    'Snapchat': [
        "Streak > life 🔥",
        "Blurry pics × 47 people 📸",
        "Streak must survive ⚡",
    ],
    'Pinterest': [
        "Planning life they'll never live 📌",
        "Saving recipes never cooked 🍕",
        "847 pins on dream home 🏠",
        "DIY that will never happen 🔨",
    ],
}

# ============================================================
# DATA STORAGE
# ============================================================

caught_devices = {}
activity_log   = []
total_caught   = 0
last_seen_time = {}

# ============================================================
# DEVICE STATUS
# ============================================================

def update_last_seen(ip):
    last_seen_time[ip] = datetime.datetime.now()

def seconds_since_seen(ip):
    if ip not in last_seen_time:
        return float('inf')
    return (
        datetime.datetime.now() - last_seen_time[ip]
    ).total_seconds()

def get_device_status(ip):
    if ip == OUR_IP:
        return 'self'
    secs = seconds_since_seen(ip)
    if secs < AWAY_TIMEOUT:
        return 'caught' if ip in caught_devices else 'online'
    elif secs < OFFLINE_TIMEOUT:
        return 'away'
    return 'offline'

def status_display(status):
    """
    Returns (icon, rich_color, label).
    Label is always one of:
    monitoring | online | away | offline | caught
    """
    return {
        'self':    (Icon.RADAR,   f"bold {Mocha.GREEN}",  "monitoring"),
        'caught':  (Icon.CAUGHT,  f"bold {Mocha.RED}",    "caught"),
        'online':  (Icon.DOT_ON,  f"{Mocha.GREEN}",       "online"),
        'away':    (Icon.AWAY,    f"{Mocha.YELLOW}",      "away"),
        'offline': (Icon.DOT_OFF, f"{Mocha.OVERLAY}",     "offline"),
    }.get(status, (Icon.DOT_OFF, Mocha.OVERLAY, "offline"))

# ============================================================
# DETECTION
# ============================================================

def detect_platform(domain):
    domain = domain.lower().strip('.')
    for root, platform in SOCIAL_MEDIA_ROOTS.items():
        if domain == root:
            return platform
        if domain.endswith('.' + root):
            return platform
    return None

def check_social_media(domain, source_ip):
    global total_caught

    # Track ALL queries → tells us device is online
    update_last_seen(source_ip)

    detected = detect_platform(domain)
    if not detected:
        return

    now       = datetime.datetime.now().strftime("%H:%M:%S")
    comedy    = random.choice(
        COMEDY_MESSAGES.get(detected, ["Caught!"])
    )
    dev_name  = get_device_display(source_ip)
    dev_color = get_device_color(source_ip)
    clean_dom = domain.lower().strip('.')

    if source_ip not in caught_devices:
        caught_devices[source_ip] = {
            'ip':            source_ip,
            'name':          dev_name,
            'color':         dev_color,
            'platforms':     {},
            'total':         0,
            'first_seen':    now,
            'last_seen':     now,
            'last_platform': detected,
            'last_comedy':   comedy,
        }

    dev = caught_devices[source_ip]

    if detected not in dev['platforms']:
        dev['platforms'][detected] = {
            'count':     1,
            'last_seen': now,
            'domain':    clean_dom,
        }
    else:
        p = dev['platforms'][detected]
        p['count']    += 1
        p['last_seen'] = now
        p['domain']    = clean_dom

    dev['total']         += 1
    dev['last_seen']      = now
    dev['last_platform']  = detected
    dev['last_comedy']    = comedy

    activity_log.append({
        'time':     now,
        'ip':       source_ip,
        'name':     dev_name,
        'color':    dev_color,
        'platform': detected,
        'comedy':   comedy,
        'domain':   clean_dom,
    })

    if len(activity_log) > 100:
        activity_log.pop(0)

    total_caught += 1

# ============================================================
# DNS
# ============================================================

def forward_dns(request):
    for server in UPSTREAM_DNS_SERVERS:
        sock = None
        try:
            sock = socket.socket(
                socket.AF_INET,
                socket.SOCK_DGRAM,
            )
            sock.settimeout(2)
            sock.sendto(request.pack(), (server, DNS_PORT))
            data, _ = sock.recvfrom(4096)
            sock.close()
            return DNSRecord.parse(data)
        except Exception:
            if sock:
                try: sock.close()
                except: pass
            continue
    return None

class SpyingResolver(BaseResolver):
    def resolve(self, request, handler):
        domain    = str(request.q.qname)
        source_ip = handler.client_address[0]
        with open("/tmp/dns_queries.log", "a") as f:
            f.write(
                f"{datetime.datetime.now().strftime('%H:%M:%S')} "
                f"{source_ip} → {domain.strip('.')}\n"
            )
        check_social_media(domain, source_ip)
        reply = forward_dns(request)
        return reply if reply else request.reply()

# ============================================================
# DISPLAY HELPERS
# ============================================================

def make_header():
    now = datetime.datetime.now().strftime("%H:%M:%S")
    online_count = sum(
        1 for ip in KNOWN_DEVICES
        if get_device_status(ip) in ('online', 'caught', 'self')
    )

    content = Text(justify="center")
    content.append(
        f"{Icon.RADAR}  EMBEDDED NETWORK SNIFFER  {Icon.RADAR}\n",
        style=f"bold {Mocha.RED}",
    )
    content.append(
        "Real-time Social Media Detection System\n",
        style=Mocha.SUBTEXT,
    )
    content.append(
        f"\n{Icon.CHART} Detections: ",
        style=Mocha.OVERLAY,
    )
    content.append(f"{total_caught}   ", style=f"bold {Mocha.PEACH}")
    content.append(f"{Icon.CAUGHT} Caught: ", style=Mocha.OVERLAY)
    content.append(
        f"{len(caught_devices)}   ",
        style=f"bold {Mocha.RED}",
    )
    content.append(f"{Icon.WIFI} Online: ", style=Mocha.OVERLAY)
    content.append(
        f"{online_count}/{len(KNOWN_DEVICES)}   ",
        style=f"bold {Mocha.GREEN}",
    )
    content.append(f"{Icon.CLOCK} ", style=Mocha.OVERLAY)
    content.append(now, style=Mocha.YELLOW)

    return Panel(
        Align.center(content),
        border_style=BORDER_MAIN,
        box=box.ROUNDED,
    )


def make_status_bar():
    t = Text()
    t.append(f"  {Icon.DNS} ", style=Mocha.OVERLAY)
    t.append("DNS  ", style=Mocha.SUBTEXT)
    t.append(f"{OUR_IP}:{DNS_PORT}  ", style=f"bold {Mocha.GREEN}")
    t.append(f"{Icon.FORWARD}  ", style=Mocha.OVERLAY)
    t.append(
        f"  {' → '.join(UPSTREAM_DNS_SERVERS)}  ",
        style=Mocha.TEAL,
    )
    t.append(f"{Icon.SHIELD}  ", style=Mocha.OVERLAY)
    t.append("Transparent Proxy ✅  ", style=Mocha.SUBTEXT)
    t.append(f"{Icon.NETWORK}  ", style=Mocha.OVERLAY)
    t.append(
        "Interrupt-driven Embedded Networking",
        style=Mocha.OVERLAY,
    )

    return Panel(
        t,
        title=(
            f"[{Mocha.SUBTEXT}]{Icon.RADAR}  System Status"
            f"[/{Mocha.SUBTEXT}]"
        ),
        border_style=BORDER_DEFAULT,
        box=box.ROUNDED,
    )


def make_devices_panel():
    """
    Each device = ONE line only.
    Format:
    [status_icon] [device_icon] [name]  [ip]  [status]
    If caught, platforms shown INLINE on same line
    after a separator — NOT on new lines.
    This prevents confusion with other devices.
    """
    t = Text()

    # Our laptop first
    ordered = (
        [(OUR_IP, KNOWN_DEVICES[OUR_IP])]
        + [
            (ip, info)
            for ip, info in KNOWN_DEVICES.items()
            if ip != OUR_IP
        ]
    )

    for ip, info in ordered:
        status               = get_device_status(ip)
        s_icon, s_color, s_label = status_display(status)

        # ── ONE LINE per device ───────────────────
        t.append(f"  {s_icon} ", style=s_color)
        t.append(
            f"{info['icon']} {info['name']}",
            style=f"bold {info['color']}",
        )
        t.append(f"  {ip}  ", style=Mocha.OVERLAY)

        # Status label
        if status == 'away':
            secs = int(seconds_since_seen(ip))
            t.append(f"{s_label} ", style=s_color)
            t.append(f"({secs}s)  ", style=Mocha.OVERLAY)
        else:
            t.append(f"{s_label}  ", style=s_color)

        # ── Platforms INLINE (same line) ─────────
        # Only if caught
        # Shows: │  TikTok×22  YouTube×8
        if ip in caught_devices and status in ('caught', 'online', 'away'):
            dev      = caught_devices[ip]
            sorted_p = sorted(
                dev['platforms'].items(),
                key=lambda x: x[1]['count'],
                reverse=True,
            )
            t.append(f"{Icon.SEP}  ", style=Mocha.OVERLAY)
            for i, (platform, pdata) in enumerate(sorted_p):
                icon_p, color_p = PLATFORM_CONFIG.get(
                    platform, ('?', Mocha.TEXT)
                )
                t.append(
                    f"{icon_p} {platform}",
                    style=color_p,
                )
                t.append(
                    f"×{pdata['count']}",
                    style=Mocha.OVERLAY,
                )
                # Separator between platforms
                if i < len(sorted_p) - 1:
                    t.append("  ", style="")

        t.append("\n")

    return Panel(
        t,
        title=(
            f"[{Mocha.YELLOW}]{Icon.WIFI}  Network Devices"
            f"[/{Mocha.YELLOW}]"
        ),
        border_style=BORDER_WARM,
        box=box.ROUNDED,
    )


def make_caught_table():
    table = Table(
        title=(
            f"[bold {Mocha.RED}]"
            f"{Icon.CAUGHT}  Caught Scrollers"
            f"[/bold {Mocha.RED}]"
        ),
        box=box.ROUNDED,
        border_style=BORDER_DEFAULT,
        header_style=f"bold {Mocha.SUBTEXT}",
        show_lines=True,
        expand=True,
    )

    table.add_column(
        f"{Icon.PHONE}  Device",
        style=Mocha.TEXT,
        justify="left",
        min_width=16,
        ratio=2,
    )
    table.add_column(
        f"{Icon.NETWORK}  Platform",
        justify="center",
        min_width=14,
        ratio=2,
    )
    table.add_column(
        f"{Icon.DNS}  Domain",
        style=Mocha.TEAL,
        justify="left",
        min_width=25,
        ratio=3,
    )
    table.add_column(
        f"{Icon.CLOCK}  Seen",
        style=Mocha.SUBTEXT,
        justify="center",
        min_width=8,
        ratio=1,
    )
    table.add_column(
        f"{Icon.CHART}  #",
        justify="center",
        min_width=5,
        ratio=1,
    )
    table.add_column(
        f"{Icon.EYE}  Activity",
        style=Mocha.SUBTEXT,
        justify="left",
        min_width=28,
        ratio=4,
    )

    if not caught_devices:
        table.add_row(
            f"[{Mocha.OVERLAY}]Waiting...[/{Mocha.OVERLAY}]",
            f"[{Mocha.OVERLAY}]─[/{Mocha.OVERLAY}]",
            f"[{Mocha.OVERLAY}]─[/{Mocha.OVERLAY}]",
            f"[{Mocha.OVERLAY}]─[/{Mocha.OVERLAY}]",
            f"[{Mocha.OVERLAY}]0[/{Mocha.OVERLAY}]",
            f"[{Mocha.OVERLAY}]Use Firefox → instagram.com[/{Mocha.OVERLAY}]",
        )
        return table

    sorted_devs = sorted(
        caught_devices.items(),
        key=lambda x: x[1]['total'],
        reverse=True,
    )

    for ip, dev in sorted_devs:
        sorted_plats = sorted(
            dev['platforms'].items(),
            key=lambda x: x[1]['count'],
            reverse=True,
        )
        first = True
        for platform, pdata in sorted_plats:
            icon_p, color_p = PLATFORM_CONFIG.get(
                platform, ('?', Mocha.TEXT)
            )
            plat_cell = Text()
            plat_cell.append(
                f"{icon_p} {platform}", style=color_p
            )

            count = pdata['count']
            if count >= 10:
                count_cell = Text(
                    str(count), style=f"bold {Mocha.RED}"
                )
            elif count >= 5:
                count_cell = Text(
                    str(count), style=f"bold {Mocha.PEACH}"
                )
            else:
                count_cell = Text(
                    str(count), style=Mocha.GREEN
                )

            if first:
                dev_cell = Text()
                dev_cell.append(
                    dev['name'],
                    style=f"bold {dev['color']}",
                )
                comedy = dev['last_comedy']
                first  = False
            else:
                dev_cell = Text()
                comedy   = ""

            table.add_row(
                dev_cell,
                plat_cell,
                pdata['domain'],
                pdata['last_seen'],
                count_cell,
                comedy,
            )

    return table


def make_activity_log():
    term_height   = console.height
    lines_to_show = max(8, term_height - 42)

    log_text = Text()

    if activity_log:
        recent = list(reversed(activity_log))[:lines_to_show]
        for entry in recent:
            icon_p, color_p = PLATFORM_CONFIG.get(
                entry['platform'], ('?', Mocha.TEXT)
            )
            log_text.append(
                f"  {Icon.CLOCK} {entry['time']}  ",
                style=Mocha.OVERLAY,
            )
            log_text.append(
                f"{entry['name']}  ",
                style=f"bold {entry['color']}",
            )
            log_text.append(
                f"{Icon.FORWARD}  ",
                style=Mocha.OVERLAY,
            )
            log_text.append(
                f"{icon_p} {entry['platform']}  ",
                style=color_p,
            )
            log_text.append(
                f"({entry['domain']})  ",
                style=Mocha.OVERLAY,
            )
            log_text.append(
                f"{entry['comedy']}\n",
                style=Mocha.SUBTEXT,
            )
    else:
        for line in [
            f"{Icon.RADAR}  Waiting for activity...",
            f"{Icon.WIFI}  Phone DNS must be {OUR_IP}",
            f"{Icon.SHIELD}  Private DNS = Off",
            f"{Icon.NETWORK}  Use Firefox or Chrome (Secure DNS off)",
        ]:
            log_text.append(
                f"  {line}\n",
                style=Mocha.OVERLAY,
            )

    shown = min(len(activity_log), lines_to_show)
    total = len(activity_log)

    return Panel(
        log_text,
        title=(
            f"[{Mocha.YELLOW}]{Icon.CHART}  Live Activity Feed  "
            f"[{Mocha.OVERLAY}]({shown}/{total})"
            f"[/{Mocha.OVERLAY}][/{Mocha.YELLOW}]"
        ),
        border_style=BORDER_WARM,
        box=box.ROUNDED,
    )


def make_footer():
    return Panel(
        Align.center(
            Text.assemble(
                (f"{Icon.NETWORK}  DNS Proxy  ", Mocha.SUBTEXT),
                ("|  ", Mocha.OVERLAY),
                (f"{Icon.DNS}  Port {DNS_PORT}  ", Mocha.SUBTEXT),
                ("|  ", Mocha.OVERLAY),
                (f"{Icon.FORWARD}  8.8.8.8 → 1.1.1.1  ", Mocha.SUBTEXT),
                ("|  ", Mocha.OVERLAY),
                (f"{Icon.SHIELD}  Educational Demo  ", Mocha.SUBTEXT),
                ("|  ", Mocha.OVERLAY),
                ("Ctrl+C to stop", Mocha.OVERLAY),
            )
        ),
        border_style=BORDER_DEFAULT,
        box=box.ROUNDED,
    )


def build_display():
    return Group(
        make_header(),
        make_status_bar(),
        make_devices_panel(),
        make_caught_table(),
        make_activity_log(),
        make_footer(),
    )

# ============================================================
# DNS SERVER
# ============================================================

def start_dns_server():
    try:
        resolver = SpyingResolver()
        server   = DNSServer(
            resolver,
            port=DNS_PORT,
            address="",
        )
        server.start_thread()
        while True:
            time.sleep(1)
    except PermissionError:
        console.print(
            f"[{Mocha.RED}]❌ Run: "
            f"sudo .venv/bin/python sniffer.py"
            f"[/{Mocha.RED}]"
        )
    except Exception as e:
        console.print(f"[{Mocha.RED}]❌ {e}[/{Mocha.RED}]")

# ============================================================
# SCOREBOARD
# ============================================================

def print_scoreboard():
    if not caught_devices:
        return

    console.print()
    console.print(Rule(
        f"[bold {Mocha.MAUVE}]{Icon.CHART}  Final Scoreboard",
        style=BORDER_DEFAULT,
    ))

    for rank, (ip, dev) in enumerate(
        sorted(
            caught_devices.items(),
            key=lambda x: x[1]['total'],
            reverse=True,
        ),
        start=1,
    ):
        console.print()
        console.print(
            f"  [{Mocha.YELLOW}]#{rank}[/{Mocha.YELLOW}]  "
            f"[bold {dev['color']}]{dev['name']}"
            f"[/bold {dev['color']}]  "
            f"[{Mocha.OVERLAY}]({dev['ip']})  "
            f"—  {dev['total']} detections"
            f"[/{Mocha.OVERLAY}]"
        )
        for platform, pdata in sorted(
            dev['platforms'].items(),
            key=lambda x: x[1]['count'],
            reverse=True,
        ):
            icon_p, color_p = PLATFORM_CONFIG.get(
                platform, ('?', Mocha.TEXT)
            )
            console.print(
                f"       [{color_p}]{icon_p} {platform}"
                f"[/{color_p}]"
                f"  [{Mocha.OVERLAY}]"
                f"×{pdata['count']}  "
                f"last: {pdata['last_seen']}  "
                f"{pdata['domain']}"
                f"[/{Mocha.OVERLAY}]"
            )
        console.print(
            f"  [{Mocha.OVERLAY}]"
            f"  {Icon.EYE}  \"{dev['last_comedy']}\""
            f"[/{Mocha.OVERLAY}]"
        )

    console.print()
    console.print(Rule(style=BORDER_DEFAULT))

# ============================================================
# MAIN
# ============================================================

def main():
    os.system('clear')

    console.print(Panel(
        Align.center(
            Text.assemble(
                (f"{Icon.RADAR}  EMBEDDED NETWORK SNIFFER\n",
                 f"bold {Mocha.MAUVE}"),
                (
                    "DNS Proxy  |  Catppuccin Mocha"
                    "  |  Nerd Fonts\n\n",
                    Mocha.SUBTEXT,
                ),
                (f"{Icon.NETWORK}  Our IP   : {OUR_IP}\n",
                 Mocha.TEXT),
                (f"{Icon.DNS}  Port     : {DNS_PORT}\n",
                 Mocha.TEXT),
                (
                    f"{Icon.FORWARD}  Upstream : "
                    f"{UPSTREAM_DNS_SERVERS[0]} → "
                    f"{UPSTREAM_DNS_SERVERS[2]}\n",
                    Mocha.TEXT,
                ),
                (
                    f"{Icon.PHONE}  Devices  : "
                    f"{len(KNOWN_DEVICES)} known\n",
                    Mocha.TEXT,
                ),
            )
        ),
        border_style=BORDER_DEFAULT,
        box=box.ROUNDED,
    ))

    console.print(
        f"\n[bold {Mocha.SUBTEXT}]"
        f"{Icon.SHIELD}  Phone Setup Checklist:"
        f"[/bold {Mocha.SUBTEXT}]"
    )

    for item in [
        "Connected to pocket wifi",
        "Static IP configured",
        f"DNS 1 = {OUR_IP}",
        "Private DNS = Off",
        "Use Firefox (recommended)",
        "OR Chrome with Secure DNS disabled",
    ]:
        console.print(
            f"  [{Mocha.GREEN}]{Icon.DOT_ON}[/{Mocha.GREEN}]"
            f"  [{Mocha.TEXT}]{item}[/{Mocha.TEXT}]"
        )

    console.print(
        f"\n[{Mocha.OVERLAY}]Press Enter to start..."
        f"[/{Mocha.OVERLAY}]"
    )
    input()
    os.system('clear')

    threading.Thread(
        target=start_dns_server,
        daemon=True,
    ).start()

    time.sleep(0.5)

    try:
        with Live(
            build_display(),
            refresh_per_second=2,
            screen=True,
        ) as live:
            while True:
                time.sleep(0.5)
                live.update(build_display())
    except KeyboardInterrupt:
        pass

    os.system('clear')
    console.print(
        f"[bold {Mocha.MAUVE}]"
        f"{Icon.RADAR}  Sniffer stopped 👋"
        f"[/bold {Mocha.MAUVE}]"
    )
    console.print(
        f"[{Mocha.YELLOW}]{Icon.ALERT}  "
        f"Set phone DNS back to 8.8.8.8!"
        f"[/{Mocha.YELLOW}]"
    )
    console.print(
        f"[{Mocha.TEXT}]{Icon.CHART}  "
        f"Total detections: {total_caught}"
        f"[/{Mocha.TEXT}]"
    )
    print_scoreboard()


if __name__ == "__main__":
    main()

