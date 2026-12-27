#!/usr/bin/env python3
"""EntryNav2 Android Auto(Jiraiya43) 공식 설치 아카이브에 한국어 메뉴를 넣어 다시 묶는다.

  python3 repack_ko.py <원본 entrynav2-android-auto-<버전>-armhf.tar> <출력 폴더>

- 실행 파일(entry-aad, aa-supervisor, libEntryAad.so)과 그 밖의 파일은 바이트 그대로 둔다.
- EntryAad_ALL_Texts.zip 에 ko-KR.txt, ko.txt 를 더한다(다른 언어 파일은 그대로). 모든 언어 파일의 id 집합이 같은지 확인.
- MD5SUMS 를 다시 만든다. UPDATE / UPDATE.sig(개발자 서명)는 바뀐 텍스트와 맞지 않으므로 뺀다
  → 이 아카이브는 우리 설치 앱(SSH, md5 확인)으로만 깐다. USB 스틱 업데이트용이 아님.
- NOTICE.txt 를 넣는다(PolyForm Noncommercial 1.0.0 Required Notice).
- iDrive 메뉴 자리를 커넥티드로(2026-12-27 사용자: 엔트리내비 플러그인 셋 다 커넥티드): EntryAad.xml 의 Android Auto 항목
  (미디어 20 / 2270 뒤) → 커넥티드 50 / 7514 뒤('Vehicle Apps' 줄, NBT Evo 와 같은 자리). 'Open Android Auto' 항목은 그 뒤 그대로.
- set-flags.txt 를 넣는다: 설치 앱이 /var/local/data/AA 에 만들 설정 파일 — kombi-off(원작자 계기판·HUD 길안내 끔).
  EntryNav2 HUD 는 우리 EntryNav2 Wide View 가 그리므로(2026-12-27 사용자). 메뉴에는 원래 이 설정 줄이 없다.
- 아카이브 이름과 안의 최상위 폴더 이름은 원본과 같다(설치 앱이 이름에서 버전을 읽음).
"""
import hashlib
import io
import os
import re
import sys
import tarfile
import xml.etree.ElementTree as ET
import zipfile

# id → 한국어. 영어 원문(en-US.txt)에 있는데 여기 없는 id 는 영어 그대로 두고 경고한다.
KO = {
    100000: "한국어",
    1: "Android Auto",
    2: "Android Auto: 연결 중...",
    10: "Android Auto 시작",
    11: "Android Auto 중지",
    13: "휴대폰에 연결 중...",
    14: "Android Auto 열기",
    15: "시동 시 자동 시작",
    16: "도움말",
    17: "무선 대신 USB 케이블",
    18: "로그 남기기",
    19: "휴대폰 GPS 사용",
    20: "NAV, MAP: Android Auto 내비게이션",
    21: "MEDIA: Android Auto 미디어",
    22: "COM: Android Auto 전화",
    23: "MENU: iDrive - BACK: 뒤로",
    24: "휴대폰 페어링됨, 소리는 블루투스로",
    26: "무료: github.com/Jiraiya43",
    28: "Android Auto 소리 (실험)",
    30: " ",
    40: "로그를 USB에 복사",
    41: "로그 복사 중...",
    42: "로그를 USB에 복사했습니다",
    43: "USB를 찾지 못했습니다",
    44: "로그 없음: 로그 남기기를 켜세요",
    45: "복사 실패",
    46: "USB로 업데이트",
    47: "USB 읽는 중...",
    48: "업데이트 설치",
    49: "이전 버전 설치",
    50: "이 버전 다시 설치",
    51: "업데이트 마치기",
    52: "이미 최신입니다",
    53: "USB에 업데이트 없음",
    54: "올바른 업데이트가 아닙니다",
    55: "이 차용 업데이트가 아닙니다",
    56: "Android Auto 중지 중...",
    57: "설치 중: 시동을 켜 두세요",
    58: "설치됨: iDrive 재시작 중",
    59: "설치됨: iDrive를 재시작하세요",
    60: "업데이트 실패: 바뀐 것 없음",
    61: "덜 됨: 다시 설치하세요",
    62: "사용 중: 잠시 후 다시",
    63: "설치를 알아보지 못했습니다",
    64: "통화 중·후진 중에는 안 됩니다",
}
# 27 = "Help - <버전>" : 버전을 원문에서 그대로 가져온다
HELP_VER = re.compile(r"^Help - (.+)$")

NAME = re.compile(r"^(entrynav2-android-auto)-([0-9A-Za-z.+-]+)-armhf\.tar$")
TEXTS = "opt/hmi/data/ro/Plugins/EntryAad/EntryAad_ALL_Texts.zip"
XML = "opt/hmi/data/ro/Plugins/EntryAad/EntryAad.xml"
MEDIA = ('insertStateID="20"', 'insertAfterFocusID="2270"')
CONNECTED = ('insertStateID="50"', 'insertAfterFocusID="7514"')
ZIP_TIME = (2026, 11, 2, 0, 0, 0)
SET_FLAGS = "# MINI Custom App Installer: /var/local/data/AA 에 만들 파일\nkombi-off\n"
NOTICE = """Required Notice: Copyright (c) 2026 Jiraiya43 - EntryNav2 Android Auto (https://github.com/Jiraiya43/EntryNav2-Android-Auto)
From release v{ver}, repackaged for the MINI Custom App Installer.
iDrive menu texts translated to Korean (ko-KR.txt, ko.txt added to EntryAad_ALL_Texts.zip); binaries unmodified.
MD5SUMS regenerated; the developer's UPDATE / UPDATE.sig removed (they no longer match), so install with the
installer app, not the USB stick update.
The installer creates /var/local/data/AA/kombi-off (set-flags.txt): the cluster / head-up display guidance is off,
because the head-up display is drawn by our EntryNav2 AA HUD.
The iDrive menu entry is moved from Media to Connected (EntryAad.xml insertStateID 50, after 7514).
Licensed under PolyForm Noncommercial 1.0.0 (see LICENSE.md). Free, not for sale.
"""


def parse(txt):
    out = {}
    for line in txt.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            if k.strip().isdigit():
                out[int(k)] = v
    return out


def build_ko(en_txt):
    en = parse(en_txt)
    ko, left = {}, []
    for k, v in en.items():
        if k == 27 and HELP_VER.match(v):
            ko[k] = "도움말 - " + HELP_VER.match(v).group(1)
        elif k in KO:
            ko[k] = KO[k]
        else:
            ko[k] = v
            left.append(k)
    order = [100000] + sorted(k for k in ko if k != 100000)
    return "".join("%d=%s\n" % (k, ko[k]) for k in order), left, len(en)


def patch_texts(data):
    zin = zipfile.ZipFile(io.BytesIO(data))
    names = [n for n in zin.namelist() if n not in ("ko-KR.txt", "ko.txt")]
    files = {n: zin.read(n) for n in names}
    if "en-US.txt" not in files:
        raise SystemExit("EntryAad_ALL_Texts.zip 에 en-US.txt 가 없습니다.")
    body, left, total = build_ko(files["en-US.txt"].decode("utf-8"))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.writestr(zipfile.ZipInfo(n, ZIP_TIME), files[n], zipfile.ZIP_DEFLATED)
        for n in ("ko-KR.txt", "ko.txt"):
            z.writestr(zipfile.ZipInfo(n, ZIP_TIME), body.encode("utf-8"), zipfile.ZIP_DEFLATED)
    out = buf.getvalue()
    with zipfile.ZipFile(io.BytesIO(out)) as z:
        sets = {n: set(parse(z.read(n).decode("utf-8"))) for n in z.namelist()}
    bad = [n for n, s in sets.items() if s != sets["en-US.txt"]]
    if bad:
        raise SystemExit("언어 파일 id 불일치: %s" % ", ".join(bad))
    print("한국어 텍스트: ko-KR.txt, ko.txt (%d개 중 %d개 번역)" % (total - 1, total - 1 - len([k for k in left if k != 100000])))
    if left:
        print("  번역 안 된 id(영어로 표시): %s — tools/en2aa/repack_ko.py 의 KO 에 추가하세요" % left)
    return out


def to_connected(data):
    """Every pluginApp on the Media screen (20) goes to Connected (50); the one after Media's row 2270 goes after 7514."""
    s = data.decode("utf-8")
    tags = re.findall(r"<pluginApp\b[^>]*>", s)
    moved = 0
    for t in tags:
        n = t
        if MEDIA[0] in n:
            n = n.replace(MEDIA[0], CONNECTED[0])
            if MEDIA[1] in n:
                n = n.replace(MEDIA[1], CONNECTED[1])
            moved += 1
        s = s.replace(t, n, 1)
    if not moved or MEDIA[1] in s:
        raise SystemExit("EntryAad.xml: 미디어 자리(20 / 2270)를 못 찾음 — 원본 XML 이 바뀌었습니다")
    ET.fromstring(s.encode("utf-8"))
    print("iDrive 메뉴: 커넥티드(50, 7514 뒤)로 %d개 항목" % moved)
    return s.encode("utf-8")


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src, outdir = sys.argv[1], sys.argv[2]
    m = NAME.match(os.path.basename(src))
    if not m:
        raise SystemExit("아카이브 이름이 이상합니다: %s" % src)
    ver, top = m.group(2), os.path.basename(src)[: -len("-armhf.tar")]
    entries = []  # (TarInfo, bytes or None)
    with tarfile.open(src) as t:
        for ti in t.getmembers():
            if not (ti.name == top or ti.name.startswith(top + "/")) or ".." in ti.name.split("/"):
                raise SystemExit("아카이브 안 경로가 이상합니다: %s" % ti.name)
            if not (ti.isfile() or ti.isdir()):
                raise SystemExit("일반 파일·폴더가 아닌 항목: %s" % ti.name)
            entries.append((ti, t.extractfile(ti).read() if ti.isfile() else None))
    rel = lambda ti: ti.name[len(top) + 1:]
    files = {rel(ti): d for ti, d in entries if d is not None}
    # 원본 MD5SUMS 로 먼저 확인(빠진 파일도 이상으로 봄)
    if "MD5SUMS" not in files or TEXTS not in files or XML not in files:
        raise SystemExit("원본 아카이브에 MD5SUMS / 텍스트 zip / EntryAad.xml 이 없습니다 — 원본 구성이 바뀌었습니다")
    for line in files["MD5SUMS"].decode().splitlines():
        if line.strip():
            h, p = line.split(None, 1)
            p = p.strip()
            if p not in files or hashlib.md5(files[p]).hexdigest() != h:
                raise SystemExit("원본 아카이브 MD5 불일치: %s" % p)
    files[TEXTS] = patch_texts(files[TEXTS])
    files[XML] = to_connected(files[XML])
    opt = sorted(p for p in files if p.startswith("opt/"))
    sums = "".join("%s  %s\n" % (hashlib.md5(files[p]).hexdigest(), p) for p in opt).encode()
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, os.path.basename(src))
    with tarfile.open(out, "w", format=tarfile.USTAR_FORMAT) as t:
        def add(ti, data):
            ti.uid = ti.gid = 0; ti.uname = ti.gname = "root"; ti.mtime = 0
            if data is not None:
                ti.size = len(data)
                t.addfile(ti, io.BytesIO(data))
            else:
                t.addfile(ti)
        for ti, d in entries:
            r = rel(ti) if ti.name != top else ""
            if r in ("UPDATE", "UPDATE.sig"):
                continue
            if r == "MD5SUMS":
                d = sums
            elif r in files and d is not None:
                d = files[r]
            add(ti, d)
        n = tarfile.TarInfo(top + "/NOTICE.txt"); n.mode = 0o644
        add(n, NOTICE.format(ver=ver).encode())
        f = tarfile.TarInfo(top + "/set-flags.txt"); f.mode = 0o644
        add(f, SET_FLAGS.encode())
    print("다시 묶음: %s (%d개 설치 파일, UPDATE/UPDATE.sig 뺌)" % (out, len(opt)))


if __name__ == "__main__":
    main()
