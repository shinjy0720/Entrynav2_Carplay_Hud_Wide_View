#!/usr/bin/env python3
"""The EntryNav2 iDrive menu "CP HUD 고급설정" (MiniHudMenu) from one table: rows.inc for mhm.cpp, the menu XML (two places: the
Connected menu as NBT Evo's, or the Media menu as entry-aad's), the texts (Korean in every iDrive language, as the NBT Evo menu),
the entry icon and the manifest.

    python3 en2wv/menu/make_menu.py <out dir>

The rows are NBT Evo's CarPlay HUD Wide View menu (Carplay-Hud-Wide-View v2/menu20.py) as far as the EntryNav2 renderer (mini_hud:
the MINI 1.6.5 chain + Wide View 0.1 glue) has them: its switch files in /var/local/data/minihud. NBT-only rows (climate, rev
counter, gear, cluster selection, diagnostic probe) are not here: EntryNav2 has none of that.
"""
import io
import os
import sys
import zipfile

NAME = 'MiniHudMenu'
CONNECTOR = 207  # Etch connector id: CarPlayMenu 201, AaHudMenu 205, EntryAad 210
PLACES = {  # insertStateID, insertAfterFocusID
    'connected': (50, 7514),  # NBT Evo's CarPlay HUD 고급설정 place (ConnectedDrive)
    'media': (20, 2270),      # entry-aad's place on EntryEVO (Media)
}
LANGS = [('ko-KR', '한국어'), ('de', 'Deutsch'), ('en-UK', 'English'), ('en-US', 'English'), ('es-ES', 'Español'), ('es-US', 'Español'),
         ('fr-CA', 'Français'), ('fr-FR', 'Français'), ('it', 'Italiano'), ('nl-NL', 'Nederlands'), ('pt', 'Português'),
         ('ru', 'Русский'), ('zh-CN', '中文'), ('zh', '中文'), ('zh-TW', '中文')]

# (state, title, rows); a row: ('check', file, present, label) | ('radio', file, word, label) | ('sub', state key, label)
MENU = [
    ('top', 'CP HUD 고급설정', [
        ('check', 'hud_guidance', True, 'CarPlay 길안내 HUD에 표시'),
        ('sub', 'wide', 'Wide View (HUD)'),
        ('sub', 'car', '차종·HUD 종류'),
        ('check', 'hud_debug', True, 'HUD 디버그 로그'),
    ]),
    # beta.4 (the user 12/18: as NBT Evo's Wide View 0.2.0-beta.64: 경로 안내중 / 안심 주행중, each 상단 표시 / 하단 표시). The
    # EntryNav2 renderer (the 1.6 glue) has one switch for the cameras and one for the song, with and without a route: those two
    # stay in the common part, marked so
    ('wide', 'Wide View (HUD)', [
        ('check', 'en2_wide_off', False, 'Wide View 화면'),
        ('check', 'hud_adas', True, '과속·구간단속 카메라 (안내·안심 공통)'),
        ('check', 'hud_song_off', False, '곡이 바뀌면 가수 - 제목 5초 (공통)'),
        ('check', 'hud_art_off', False, '앨범 아트'),
        ('check', 'hud_scroll_off', False, '긴 글 흐르기'),
        ('sub', 'route', '경로 안내중'),
        ('sub', 'free', '안심 주행중'),
    ]),
    ('route', '경로 안내중', [
        ('sub', 'rt', '상단 표시'),
        ('sub', 'rb', '하단 표시'),
    ]),
    ('rt', '상단 표시', [
        ('check', 'hud_lanes_off', False, '차로 안내'),
        ('check', 'hud_eta_off', False, '도착시간·남은거리'),
        ('check', 'hud_glow_off', False, '화살표 글로우 (거리별 색)'),  # 1.1.1 (Wide View 1.0.31, NBT Evo's row)
        ('check', 'hud_blink_off', False, '턴 직전 초록 깜빡임 (글로우 끌 때만)'),
        ('check', 'hud_arrow_warn_off', False, '과속 때 주황 화살표'),
        ('check', 'hud_cam_yield_off', False, '차의 카메라 경고 때 양보'),
    ]),
    ('rb', '하단 표시', [
        ('check', 'hud_next_off', False, '다음 턴'),
    ]),
    ('free', '안심 주행중', [
        ('sub', 'ft', '상단 표시'),
        ('sub', 'fb', '하단 표시'),
    ]),
    ('ft', '상단 표시', [
        ('check', 'hud_car_move_off', False, '차 움직이기'),
        ('sub', 'mid', '가운데 화면'),
        ('sub', 'theme', '테마'),        # 12/19 (Wide View 1.0.2)
        ('sub', 'tag', '맨 위 문구'),
    ]),
    ('fb', '하단 표시', [
        ('check', 'hud_offnavi_off', False, '동·도로·주행시간'),
    ]),
    ('mid', '가운데 화면', [
        ('radio', 'wideview_car', None, '지금 곡 (항상)'),
        ('radio', 'wideview_car', 'chg', '지금 곡 (바뀔 때만)'),
        ('radio', 'wideview_car', 'nil', '비우기'),
        ('radio', 'wideview_car', 'f56', '3도어 (F56)'),
        ('radio', 'wideview_car', 'f55', '5도어 (F55)'),
        ('radio', 'wideview_car', 'f57', '컨버터블 (F57)'),
        ('radio', 'wideview_car', 'f54', '클럽맨 (F54)'),
        ('radio', 'wideview_car', 'f60', '컨트리맨 (F60)'),
    ]),
    # 12/19 테마(file wideview_theme). 12/20 (the user): 기본 + 봄/여름/가을/겨울 › 둘 중 하나 (Wide View 1.0.8: 계절 테마 6개,
    # 겨울 둘에 눈). '기본' 이 이 묶음의 첫 줄(= 파일 없음, mhm.cpp) — 계절 목록은 뒤에 둠
    ('theme', '테마', [
        ('radio', 'wideview_theme', None, '기본'),
        ('sub', 'th_spring', '봄'),
        ('sub', 'th_summer', '여름'),
        ('sub', 'th_autumn', '가을'),
        ('sub', 'th_winter', '겨울'),
    ]),
    ('th_spring', '봄', [
        ('radio', 'wideview_theme', 'tokyo', '봄 - 도쿄'),
        ('radio', 'wideview_theme', 'hanok', '봄 - 벚꽃 한옥'),
    ]),
    ('th_summer', '여름', [
        ('radio', 'wideview_theme', 'beach', '여름 - 해변'),
        ('radio', 'wideview_theme', 'nyc', '여름 - 뉴욕'),
    ]),
    ('th_autumn', '가을', [
        ('radio', 'wideview_theme', 'ginkgo', '가을 - 은행나무 공원'),
        ('radio', 'wideview_theme', 'country', '가을 - 시골 마을'),
    ]),
    ('th_winter', '겨울', [
        ('radio', 'wideview_theme', 'winter', '겨울 - 눈 덮인 마을'),
        ('radio', 'wideview_theme', 'uk', '겨울 - 웨스트민스터'),
    ]),
    ('tag', '맨 위 문구', [  # 12/19: the line at the top without a route (file wideview_tag, no file = Made by. Musthav)
        ('radio', 'wideview_tag', None, 'Made by. Musthav'),  # first: no file (mhm.cpp: the first row of a group = no file)
        ('radio', 'wideview_tag', 'off', '없음'),
        ('radio', 'wideview_tag', 'nn', 'MINI. NOT NORMAL'),
        ('radio', 'wideview_tag', 'love', 'MINI. BIG LOVE'),
    ]),
    ('car', '차종·HUD 종류', [
        ('radio', 'hud_car', 'mini_hud', 'MINI + HUD'),
        ('radio', 'hud_car', 'mini', 'MINI'),
        ('radio', 'hud_car', 'auto', '자동'),
        ('radio', 'hud_car', '6wa', 'BMW 6WA 계기판'),
        ('radio', 'hud_car', '6wb', 'BMW 6WB 계기판'),
        ('radio', 'hud_car', '6wb_hud', 'BMW 6WB 계기판 + HUD'),
        ('radio', 'hud_car', 'hud_only', 'BMW 6WB, HUD만'),
    ]),
]


def build():
    """ids: states 20 + 10 per state; rows from 200 (action a, component a+1000, model a+2000, text model a+3000, text id)."""
    states = {key: 20 + 10 * i for i, (key, _, _) in enumerate(MENU)}
    texts = {1: MENU[0][1]}
    st_text = {}
    nid = 200  # beta.4: states reach 120 (12 states)
    rows = []  # (state key, kind, action, comp, model, tmodel, textid, extra)
    tid = 10
    for key, title, items in MENU:
        st_text[key] = (states[key] + 1000, tid)  # the state's title model / text
        texts[tid] = title
        tid += 1
        for it in items:
            a = nid
            nid += 1
            texts[tid] = it[-1]
            rows.append((key, it, a, a + 1000, a + 2000, a + 3000, tid))
            tid += 1
    return states, texts, st_text, rows


def rows_inc(rows):
    c = ['// generated by make_menu.py: do not edit', 'const Check kChecks[] = {']
    for key, it, a, comp, model, tm, t in rows:
        if it[0] == 'check':
            c.append('  { "%s", %du, %du, %s },' % (it[1], a, model, 'true' if it[2] else 'false'))
    c.append('};')
    c.append('const Radio kRadios[] = {')
    groups = {}
    for key, it, a, comp, model, tm, t in rows:
        if it[0] == 'radio':
            g = groups.setdefault(it[1], len(groups))
            c.append('  { "%s", %s, %du, %du, %du },' % (it[1], '"%s"' % it[2] if it[2] else '0', a, model, g))
    c.append('};')
    return '\n'.join(c) + '\n'


def xml(place, states, st_text, rows):
    sid, focus = PLACES[place]
    top_title = MENU[0][1]
    o = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<!-- %s: CP HUD 고급설정 for EntryNav2 (en2wv/menu/make_menu.py, place "%s"). Checkboxes and radio buttons are raActions with'
         ' raBoolModels that libMiniHudMenu.so answers; submenus are buttons with an hmiAction. -->' % (NAME, place),
         '<pluginApps>',
         '  <pluginApp applicationType="Custom" insertStateID="%d" insertAfterFocusID="%d" text="%s" textModel="10">' % (sid, focus, top_title),
         '    <entryButton action="2" id="1" model="10" imageModel="11" text="%s"/>' % top_title,
         '    <actions>',
         '      <combinedAction id="2">',
         '        <actions>',
         '          <raAction id="3"/>',
         '          <hmiAction id="4" target="%d"/>' % states['top'],
         '        </actions>',
         '      </combinedAction>']
    for key, it, a, comp, model, tm, t in rows:
        if it[0] == 'sub':
            o.append('      <hmiAction id="%d" target="%d"/>' % (a, states[it[1]]))
        else:
            o.append('      <raAction id="%d"/>' % a)
    o += ['    </actions>', '    <models>',
          '      <textIdModel id="10" textId="1"><synonyms/></textIdModel>',
          '      <imageIdModel id="11" imageId="57001"/>']
    for key, (m, t) in st_text.items():
        o.append('      <textIdModel id="%d" textId="%d"><synonyms/></textIdModel>' % (m, t))
    for key, it, a, comp, model, tm, t in rows:
        if it[0] == 'sub':
            o.append('      <textIdModel id="%d" textId="%d"><synonyms/></textIdModel>' % (model, t))
        else:
            o.append('      <raBoolModel id="%d"/>' % model)
            o.append('      <textIdModel id="%d" textId="%d"><synonyms/></textIdModel>' % (tm, t))
    o += ['    </models>', '    <hmiStates>']
    for key, title, items in MENU:
        m, _ = st_text[key]
        o.append('      <hmiState id="%d" text="%s" textModel="%d">' % (states[key], title, m))
        o.append('        <components>')
        for k2, it, a, comp, model, tm, t in rows:
            if k2 != key:
                continue
            if it[0] == 'sub':
                o.append('          <button action="%d" id="%d" model="%d" text=""/>' % (a, comp, model))
            elif it[0] == 'check':
                o.append('          <checkbox action="%d" id="%d" model="%d" text="" textModel="%d"/>' % (a, comp, model, tm))
            else:
                o.append('          <radiobutton action="%d" id="%d" model="%d" text="" textModel="%d"/>' % (a, comp, model, tm))
        o.append('        </components>')
        o.append('      </hmiState>')
    o += ['    </hmiStates>', '  </pluginApp>', '</pluginApps>']
    return '\n'.join(o) + '\n'


def manifest(place):
    return ('<?xml version="1.0" encoding="utf-8"?>\n<plugin>\n\t<name>%s</name>\n\t<type>App</type>\n\t<file>{pluginDir}/%s</file>\n'
            '\t<config>\n\t\t<autoStart>yes</autoStart>\n\t\t<dependencies>\n\t\t\t<pluginAppConnector>\n\t\t\t\t<type>Etch</type>\n'
            '\t\t\t\t<id>%d</id>\n\t\t\t\t<asyncCallbacks>yes</asyncCallbacks>\n\t\t\t</pluginAppConnector>\n\t\t</dependencies>\n'
            '\t\t<parameters>\n\t\t\t<DescFile>{pluginDir}/%s.xml</DescFile>\n\t\t\t<TextDBFile>{pluginDir}/%s_ALL_Texts.zip</TextDBFile>\n'
            '\t\t\t<ImageDBFile>{pluginDir}/%s_ALL_Images.zip</ImageDBFile>\n\t\t</parameters>\n\t</config>\n</plugin>\n'
            % (NAME, NAME, CONNECTOR, NAME, NAME, NAME))


def zip_bytes(files):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            zi = zipfile.ZipInfo(name, (2026, 12, 18, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
    return b.getvalue()


def icon():
    """A plain entry icon of our own: a windscreen HUD's arrow in a rounded box, white on transparent, 48x48."""
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (48, 48), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((3, 9, 45, 39), 6, outline=(255, 255, 255, 255), width=3)
    d.polygon([(24, 14), (33, 24), (27, 24), (27, 34), (21, 34), (21, 24), (15, 24)], fill=(255, 255, 255, 255))
    b = io.BytesIO()
    im.save(b, 'PNG')
    return b.getvalue()


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    states, texts, st_text, rows = build()
    open(os.path.join(out, 'rows.inc'), 'w').write(rows_inc(rows))
    for place in PLACES:
        d = os.path.join(out, place)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, NAME + '.xml'), 'w', encoding='utf-8').write(xml(place, states, st_text, rows))
        open(os.path.join(d, NAME + '.manifest'), 'w').write(manifest(place))
    body = ''.join('%d=%s\n' % (k, v) for k, v in sorted(texts.items()))
    tz = zip_bytes([('%s.txt' % code, ('100000=%s\n' % lang + body).encode('utf-8')) for code, lang in LANGS])
    open(os.path.join(out, NAME + '_ALL_Texts.zip'), 'wb').write(tz)
    open(os.path.join(out, NAME + '_ALL_Images.zip'), 'wb').write(zip_bytes([('57001.png', icon())]))
    n = sum(1 for r in rows if r[1][0] != 'sub')
    print('menu: %d rows (%d switches) in %d states, places %s' % (len(rows), n, len(MENU), ', '.join(PLACES)))


if __name__ == '__main__':
    main()
