# -*- coding: utf-8 -*-
"""把 make_template.py 的行号表（WRAPS / REPLACES / CHECK / CSS_END / BODY_END /
EXPECT_LINES）从某个基准 index.html 重映射到当前 index.html。

基准默认取 git HEAD:index.html —— 也就是表格上次同步时对应的版本。
只做机械重映射；落在被改写/删除区块里的旧行会报出来，需要手工处理。

用法：
    python configurator/tools/remap_template_lines.py [基准ref]
"""
import difflib
import importlib.util
import io
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "index.html")
TOOL = os.path.join(ROOT, "configurator", "tools", "make_template.py")


def git_show_lines(ref):
    r = subprocess.run(["git", "-C", ROOT, "show", "%s:index.html" % ref],
                       capture_output=True)
    if r.returncode != 0:
        raise SystemExit("git show %s:index.html 失败: %s"
                         % (ref, r.stderr.decode("utf-8", "replace")))
    return r.stdout.decode("utf-8").replace("\r\n", "\n").split("\n")


def load_tool():
    spec = importlib.util.spec_from_file_location("make_template", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def make_map(old, new):
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    m = {}
    dead = {}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                m[i1 + k + 1] = j1 + k + 1
        elif op == "insert":
            for k in range(i1, i2):
                pass
        else:  # replace / delete
            for k in range(i1, i2):
                dead[k + 1] = j1 + 1
    return m, dead, sm


def emit(mod, wraps, replaces, check, expect, css_end, body_end):
    out = []
    out.append("WRAPS = [")
    for a, b, feat in wraps:
        out.append("    (%d, %d, %r)," % (a, b, feat))
    out.append("]")
    out.append("")
    out.append("REPLACES = [")
    for a, b, rep in replaces:
        out.append("    (%d, %d, %r)," % (a, b, rep))
    out.append("]")
    out.append("")
    out.append("CHECK = [")
    for n, want in check:
        out.append("    (%d, %r)," % (n, want))
    out.append("]")
    out.append("")
    out.append("EXPECT_LINES = %d" % expect)
    out.append("")
    out.append("CSS_END, BODY_END = %d, %d" % (css_end, body_end))
    return "\n".join(out) + "\n"


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
    old = git_show_lines(ref)
    new = io.open(SRC, "rb").read().decode("utf-8").replace("\r\n", "\n").split("\n")
    mod = load_tool()
    if ref == "HEAD" and len(old) - 1 != mod.EXPECT_LINES:
        print("!! 注意：%s:index.html 是 %d 行，表格基准是 %d 行（表格可能已过期）"
              % (ref, len(old) - 1, mod.EXPECT_LINES))
    m, dead, sm = make_map(old, new)


    def mp(n, what):
        if n in m:
            return m[n]
        if n in dead:
            # 改写区块：指向替换块首行；后面的 CHECK 校验会把对不上的条目挑出来
            print(".. %s 第 %d 行落在改写区块 -> 取新第 %d 行" % (what, n, dead[n]))
            return dead[n]
        print("!! %s 第 %d 行未映射（旧:%r）" % (what, n, old[n - 1].strip()[:60]))
        return None

    bad = False
    wraps = []
    for a, b, feat in mod.WRAPS:
        na, nb = mp(a, "WRAPS(" + feat + ")"), mp(b, "WRAPS(" + feat + ")")
        if na is None or nb is None:
            bad = True
            continue
        wraps.append((na, nb, feat))
    replaces = []
    for a, b, rep in mod.REPLACES:
        na, nb = mp(a, "REPLACES"), mp(b, "REPLACES")
        if na is None or nb is None:
            bad = True
            continue
        replaces.append((na, nb, rep))
    check = []
    for n, want in mod.CHECK:
        nn = mp(n, "CHECK")
        if nn is None:
            bad = True
            continue
        check.append((nn, want))

    # 新增块：包豪斯主题（v0.6）
    def find_line(sub, start=1):
        for i in range(start, len(new) + 1):
            if sub in new[i - 1]:
                return i
        raise SystemExit("找不到: " + sub)

    bh_css_comment = find_line("包豪斯节点 [BAUHAUS]")
    bh_css_start = bh_css_comment - 1  # 注释首行 /* ====
    bh_css_end = find_line("html[data-theme=\"bauhaus\"] .theme-wipe span")
    bh_mark_comment = find_line("包豪斯主题的构成主义装饰层")
    bh_mark_start = find_line("<div class=\"bh-layer\"", bh_mark_comment + 1)
    bh_mark_end = bh_mark_start + 15  # bh-layer 关闭行（16 行整块）
    while new[bh_mark_end - 1].strip() != "</div>":
        bh_mark_end += 1
    bh_mode0 = find_line("MODE_COLORS.bauhaus =")
    bh_mode1 = find_line("MODE_SOFT.bauhaus =")
    bh_item = find_line("ITEM_HEIGHT_VH.bauhaus = 0.07;")
    bh_info0 = find_line("THEME_INFO.bauhaus =")
    bh_info1 = find_line("THEME_ORDER.push('bauhaus');", bh_info0)

    wraps.extend([
        (bh_css_start, bh_css_end, "theme_bauhaus"),
        (bh_mark_comment, bh_mark_end, "theme_bauhaus"),
        (bh_mode0, bh_mode1, "theme_bauhaus"),
        (bh_item, bh_item, "theme_bauhaus"),
        (bh_info0, bh_info1, "theme_bauhaus"),
    ])
    check.extend([
        (bh_css_start, "/* ====================================================="),
        (bh_css_comment, "包豪斯节点 [BAUHAUS]"),
        (bh_css_end, "html[data-theme=\"bauhaus\"] .theme-wipe span"),
        (bh_mark_comment, "<!-- 包豪斯主题的构成主义装饰层"),
        (bh_mark_start, "<div class=\"bh-layer\" aria-hidden=\"true\">"),
        (bh_mark_end, "</div>"),
        (bh_mode0, "MODE_COLORS.bauhaus ="),
        (bh_mode1, "MODE_SOFT.bauhaus ="),
        (bh_item, "ITEM_HEIGHT_VH.bauhaus = 0.07;"),
        (bh_info0, "THEME_INFO.bauhaus ="),
        (bh_info1, "THEME_ORDER.push('bauhaus');"),
    ])

    css_end = mp(mod.CSS_END, "CSS_END") or find_line("</style>")
    body_end = mp(mod.BODY_END, "BODY_END") or find_line("<script>") - 1
    expect = len(new) - 1

    if bad:
        print("!! 有无法机械重映射的条目，make_template.py 未改动")
        return 1

    # 校验 remap 后的 CHECK
    fails = []
    for n, want in check:
        if n > len(new) or want not in new[n - 1]:
            fails.append((n, want, new[n - 1].strip()[:60] if n <= len(new) else "(越界)"))
    if fails:
        print("!! %d 条 CHECK 在新区块里对不上：" % len(fails))
        for n, want, got in fails[:40]:
            print("   第 %d 行 期望含 %r\n             实际 %r" % (n, want, got))
        print("!! make_template.py 未改动")
        return 1

    text = io.open(TOOL, "r", encoding="utf-8").read()
    a = text.index("WRAPS = [")
    b = text.index("# 全局文本替换")
    new_tables = emit(mod, wraps, replaces, check, expect, css_end, body_end)
    text = text[:a] + new_tables + "\n" + text[b:]
    io.open(TOOL, "w", encoding="utf-8", newline="\n").write(text)
    print("remapped %d wraps / %d replaces / %d checks -> %d lines (css_end=%d body_end=%d)"
          % (len(wraps), len(replaces), len(check), expect, css_end, body_end))
    return 0


if __name__ == "__main__":
    sys.exit(main())
