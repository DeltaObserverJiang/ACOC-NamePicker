# -*- coding: utf-8 -*-
"""把 index.html 转换成带功能标记的模板 res/template.html。

标记行形如：
    <!--@MOD:multi-->      (HTML)
    /*@MOD:multi*/         (CSS / JS)
...同类标记 @/MOD 收尾
配置器按标记裁剪被关闭的功能，并替换 @@XXX@@ 占位符。

WRAPS / REPLACES 记的是行号：index.html 一改行号就整体位移。所以这里配了
CHECK —— 每条边界行的原文片段。跑之前先逐条核对，对不上就报错退出，
免得标记插错位置、生成一份看着正常其实少块多块的模板。行号漂了就跑
    python configurator/tools/remap_template_lines.py
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "index.html")
DST = os.path.join(ROOT, "configurator", "res", "template.html")

# (起始行, 结束行, 功能名)，行号从 1 开始且含两端
WRAPS = [
    (348, 348, 'theme_classic'),
    (625, 788, 'theme_at'),
    (790, 818, 'theme_switch'),
    (1067, 1080, 'roster'),
    (1101, 1112, 'multi'),
    (1114, 1125, 'char'),
    (1133, 1133, 'menu'),
    (1146, 1148, 'deduct'),
    (1149, 1151, 'multi'),
    (1152, 1154, 'char'),
    (1167, 1173, 'modeswitch'),
    (1175, 1175, 'prob'),
    (1176, 1176, 'fixed'),
    (1177, 1177, 'stats'),
    (1178, 1178, 'other'),
    (1180, 1182, 'prob'),
    (1183, 1186, 'fixed'),
    (1187, 1189, 'stats'),
    (1190, 1217, 'other'),
    (1191, 1200, 'theme_switch'),
    (1201, 1208, 'data'),
    (1209, 1209, 'exp'),
    (1212, 1215, 'glitch'),
    (1225, 1225, 'theme_switch'),
    (2284, 2289, 'modeswitch'),
    (1747, 1769, 'roster'),
    (1931, 2167, 'multi'),
    (2169, 2282, 'char'),
    (2380, 2408, 'menu'),
    (2410, 2425, 'prob'),
    (2427, 2435, 'fixed'),
    (2442, 2472, 'stats'),
    (2474, 2487, 'exp'),
    (2489, 2494, 'glitch'),
    (2496, 2531, 'data'),
    (2533, 2615, 'theme_switch'),
    (820, 1029, 'theme_bauhaus'),
    (1227, 1243, 'theme_bauhaus'),
    (1678, 1680, 'theme_bauhaus'),
    (1721, 1721, 'theme_bauhaus'),
    (2540, 2541, 'theme_bauhaus'),
]

REPLACES = [
    (1071, 1075, '@@ROSTER_BTN@@'),
    (1398, 1409, '@@BOOT_TAIL@@'),
    (1414, 1479, '@@ROSTER_CONST@@'),
    (1747, 1750, '@@ROSTER_LISTENER@@'),
    (1247, 1247, '        const FEATURES = @@FEATURES@@;'),
]

CHECK = [
    (348, '--bg-image: url(data:image/webp;base64,UklGRmi6AABXRUJQV'),
    (348, '--bg-image: url(data:image/webp;base64,UklGRmi6AABXRUJQV'),
    (625, '/* ====================================================='),
    (788, '}'),
    (790, '/* ====================================================='),
    (818, 'html[data-theme="at"] .theme-desc { color: #cdd5e5; }'),
    (1067, '<div class="startup-screen hidden" id="startupScreen" st'),
    (1080, '</div>'),
    (1101, '<div class="multi-container fade-component ui-hidden" id'),
    (1112, '</div>'),
    (1114, '<div class="char-mode-container fade-component ui-hidden'),
    (1125, '</div>'),
    (1133, '<div class="menu-btn fade-component ui-hidden" id="openM'),
    (1133, '<div class="menu-btn fade-component ui-hidden" id="openM'),
    (1146, '<div class="mode-option-zone" id="zone-deduct" data-targ'),
    (1148, '</div>'),
    (1149, '<div class="mode-option-zone" id="zone-multi" data-targe'),
    (1151, '</div>'),
    (1152, '<div class="mode-option-zone" id="zone-char" data-target="char">'),
    (1154, '</div>'),
    (1167, '<div class="mode-control-area">'),
    (1173, '</div>'),
    (2284, "document.getElementById('triggerModeSelectBtn').addEventListener"),
    (2289, '});'),
    (1175, '<button class="tab-btn active" data-tab="prob">概率修改</button>'),
    (1175, '<button class="tab-btn active" data-tab="prob">概率修改</button>'),
    (1176, '<button class="tab-btn" data-tab="fixed">顺位设定</button>'),
    (1176, '<button class="tab-btn" data-tab="fixed">顺位设定</button>'),
    (1177, '<button class="tab-btn" data-tab="stats">统计数据</button>'),
    (1177, '<button class="tab-btn" data-tab="stats">统计数据</button>'),
    (1178, '<button class="tab-btn" data-tab="other">其他</button>'),
    (1178, '<button class="tab-btn" data-tab="other">其他</button>'),
    (1180, '<div class="tab-content active" id="tab-prob">'),
    (1182, '</div>'),
    (1183, '<div class="tab-content" id="tab-fixed">'),
    (1186, '</div>'),
    (1187, '<div class="tab-content" id="tab-stats">'),
    (1189, '</div>'),
    (1190, '<div class="tab-content" id="tab-other">'),
    (1217, '</div>'),
    (1191, '<h3>界面主题</h3>'),
    (1200, '<hr class="menu-hr" style="border:none; border-top:1px s'),
    (1201, '<h3>高级数据管理</h3>'),
    (1208, '<hr class="menu-hr" style="border:none; border-top:1px s'),
    (1209, '<button class="small-btn" id="unlockExpBtn" style="color'),
    (1209, '<button class="small-btn" id="unlockExpBtn" style="color'),
    (1212, '<label style="font-size: 0.9rem; color: var(--primary-co'),
    (1215, '</label>'),
    (1225, '<div class="theme-wipe" id="themeWipe"><i></i><i></i><i>'),
    (1225, '<div class="theme-wipe" id="themeWipe"><i></i><i></i><i>'),
    (1747, 'CLASS_PRESETS.forEach((p, i) => {'),
    (1769, '});'),
    (1931, 'let multiDrawCount = 12; let multiColsData = []; let mul'),
    (2167, '});'),
    (2169, 'let charColsData = []; let charWinner = null; let charAn'),
    (2282, '});'),
    (2380, "document.getElementById('openMenuBtn').addEventListener("),
    (2408, '});'),
    (2410, 'function renderProbTable() {'),
    (2425, '}'),
    (2427, 'function renderFixedTable() {'),
    (2435, '}'),
    (2442, 'function updateStatsTable() {'),
    (2472, '}'),
    (2474, "document.getElementById('unlockExpBtn').addEventListener"),
    (2487, '});'),
    (2489, "document.getElementById('glitchProbInput').addEventListe"),
    (2494, '});'),
    (2496, "document.getElementById('exportConfigBtn').addEventListe"),
    (2531, '});'),
    (2533, "const themeWipe = document.getElementById('themeWipe');"),
    (2615, 'updateThemePanel();'),
    (1071, '<div style="max-height:44vh; overflow-y:auto; margin:0 -'),
    (1075, '</div>'),
    (1398, 'setTimeout(() => {'),
    (1409, '}, 400);'),
    (1414, '/* 班级名单：由配置器写入 */'),
    (1479, '];'),
    (1747, 'CLASS_PRESETS.forEach((p, i) => {'),
    (1750, '});'),
    (1247, 'const FEATURES = {char: true, data: true, deduct: true, '),
    (1247, 'const FEATURES = {char: true, data: true, deduct: true, '),
    (820, '/* ====================================================='),
    (821, '包豪斯节点 [BAUHAUS]'),
    (1029, 'html[data-theme="bauhaus"] .theme-wipe span'),
    (1227, '<!-- 包豪斯主题的构成主义装饰层'),
    (1228, '<div class="bh-layer" aria-hidden="true">'),
    (1243, '</div>'),
    (1678, 'MODE_COLORS.bauhaus ='),
    (1680, 'MODE_SOFT.bauhaus ='),
    (1721, 'ITEM_HEIGHT_VH.bauhaus = 0.07;'),
    (2540, 'THEME_INFO.bauhaus ='),
    (2541, "THEME_ORDER.push('bauhaus');"),
]

EXPECT_LINES = 2647

CSS_END, BODY_END = 1031, 1244

# 全局文本替换：模板里的主题名要留给配置器填
SUBS = [
    ('data-theme="at">', 'data-theme="@@THEME@@">'),
]


def kind(n):
    if n <= CSS_END:
        return "css"
    return "html" if n <= BODY_END else "js"


def verify(lines):
    """行号与原文对不上时，直接说清哪条对不上。"""
    bad = []
    if len(lines) - 1 != EXPECT_LINES:
        print("!! index.html 现在 %d 行，表格对应的是 %d 行"
              % (len(lines) - 1, EXPECT_LINES))
    for n, want in CHECK:
        if n > len(lines) or want not in lines[n - 1]:
            got = lines[n - 1].strip()[:56] if n <= len(lines) else "(越界)"
            bad.append((n, want, got))
    if bad:
        print("!! 有 %d 条边界对不上，模板没有生成：" % len(bad))
        for n, want, got in bad[:20]:
            print("   第 %d 行 期望含 %r\n             实际是 %r" % (n, want, got))
        print("   先跑： python configurator/tools/remap_template_lines.py")
        return False
    return True


def main():
    with io.open(SRC, "rb") as f:
        lines = f.read().decode("utf-8").replace("\r\n", "\n").split("\n")

    if not verify(lines):
        return 1

    ops = {}

    def add(n, item):
        ops.setdefault(n, []).append(item)

    for a, b, feat in WRAPS:
        add(a, ("open", feat))
        add(b + 1, ("close", feat))
    for a, b, rep in REPLACES:
        add(a, ("replace", rep))
        for k in range(a + 1, b + 1):
            add(k, ("skip",))

    out = []
    for n, line in enumerate(lines, 1):
        items = ops.get(n)
        if items is None:
            out.append(line)
            continue
        kinds = [it[0] for it in items]
        reps = [it[1] for it in items if it[0] == "replace"]
        if "skip" in kinds and not reps:
            continue
        k = kind(n)
        # 同一行既有收尾又有起始时，先收尾再起始，保证结构是并列而非嵌套
        for it in items:
            if it[0] == "close":
                out.append("<!--@/MOD-->" if k == "html" else "/*@/MOD*/")
        for it in items:
            if it[0] == "open":
                out.append("<!--@MOD:%s-->" % it[1] if k == "html"
                           else "/*@MOD:%s*/" % it[1])
        if reps:
            out.append(reps[0])
            continue
        out.append(line)

    result = "\n".join(out)

    for a, b in SUBS:
        if a not in result:
            print("!! 未命中:", a[:70].replace("\n", "\\n"))
            return 1
        result = result.replace(a, b)

    result = result.replace("\n", "\r\n")
    with io.open(DST, "wb") as f:
        # 不写 BOM：模板到成品这一段只是替换与裁剪，成品的开头就该和
        # index.html 逐字节一致，多一个 BOM 会白添一处差异
        f.write(result.encode("utf-8"))
    print("written", DST, len(result), "chars,", result.count("\r\n") + 1, "lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
