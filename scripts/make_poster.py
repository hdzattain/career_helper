#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Career Helper — architecture poster generator.
Design philosophy: "Schematic Constellation" (see docs/architecture/DESIGN_PHILOSOPHY.md).
Renders a 3-plate bilingual (ZH/EN) plate set:
  I.  Delivery Architecture  交付架构
  II. Evolution Roadmap      演进路线
  III.Deployment Plan        落地部署
Outputs a single PDF + one PNG per plate into docs/architecture/.
Pure matplotlib (vector), CJK via Noto Sans CJK SC.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle, PathPatch
from matplotlib.path import Path
from matplotlib.font_manager import FontProperties
from matplotlib.backends.backend_pdf import PdfPages

# ----------------------------------------------------------------------------- fonts
NOTO = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
NOTO_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
MONO = "/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf"
fp = FontProperties(fname=NOTO)
fpb = FontProperties(fname=NOTO_B)
fpm = FontProperties(fname=MONO)

# ----------------------------------------------------------------------------- palette
BG     = "#0B1220"
PANEL  = "#101D33"
PANEL2 = "#0D1729"
HAIR   = "#1E3050"
HAIR2  = "#152338"
INK    = "#EAEEF7"
MUTE   = "#90A2C0"
FAINT  = "#5C7099"
AMBER  = "#E7AC44"
TEAL   = "#45BBA8"
VIOLET = "#9B86EA"
BLUE   = "#5293E2"
ROSE   = "#E27084"
GREEN  = "#5FBE8E"

W, H = 160.0, 100.0

# ----------------------------------------------------------------------------- helpers
def new_page():
    fig = plt.figure(figsize=(16, 10))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off")
    fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    ax.add_patch(Rectangle((0, 0), W, H, fc=BG, ec="none", zorder=0))
    return fig, ax

def grid(ax):
    for gx in range(0, int(W) + 1, 8):
        ax.plot([gx, gx], [0, H], color=HAIR2, lw=0.35, zorder=0.5, alpha=0.55)
    for gy in range(0, int(H) + 1, 8):
        ax.plot([0, W], [gy, gy], color=HAIR2, lw=0.35, zorder=0.5, alpha=0.55)
    # corner registration ticks
    for (cx, cy) in [(3, 3), (W - 3, 3), (3, H - 3), (W - 3, H - 3)]:
        ax.plot([cx - 1.4, cx + 1.4], [cy, cy], color=FAINT, lw=0.8, zorder=1)
        ax.plot([cx, cx], [cy - 1.4, cy + 1.4], color=FAINT, lw=0.8, zorder=1)

def rrect(ax, x, y, w, h, fc, ec, lw=0.9, rad=1.1, z=2, alpha=1.0):
    p = FancyBboxPatch((x + rad, y + rad), w - 2 * rad, h - 2 * rad,
                       boxstyle=f"round,pad={rad},rounding_size={rad}",
                       fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha,
                       mutation_aspect=1.0)
    ax.add_patch(p); return p

def text(ax, x, y, s, size, color, font=fp, ha="left", va="center", z=5, alpha=1.0, ls=None):
    t = ax.text(x, y, s, fontproperties=font, fontsize=size, color=color,
                ha=ha, va=va, zorder=z, alpha=alpha)
    if ls is not None:
        try: t.set_fontproperties(font)
        except Exception: pass
    return t

def spaced(ax, x, y, s, size, color, font, dx, z=6):
    """Title letters with manual tracking for an airy, thin look."""
    cx = x
    for ch in s:
        ax.text(cx, y, ch, fontproperties=font, fontsize=size, color=color,
                ha="left", va="center", zorder=z)
        cx += dx if ch != " " else dx * 0.6
    return cx

def card(ax, x, y, w, h, en, zh, accent, code=None, en_size=11.5, zh_size=8.6,
         fc=PANEL, body=None):
    rrect(ax, x, y, w, h, fc=fc, ec=HAIR, lw=0.9, rad=1.0, z=2)
    ax.add_patch(Rectangle((x + 1.4, y + h - 2.0), 4.6, 0.7, fc=accent, ec="none", zorder=3))
    text(ax, x + 1.5, y + h - 4.4, en, en_size, INK, font=fpb, va="center")
    if zh:
        text(ax, x + 1.5, y + h - 7.6, zh, zh_size, MUTE, font=fp, va="center")
    if code:
        text(ax, x + w - 1.6, y + h - 2.3, code, 6.7, accent, font=fpm, ha="right", va="center")
    if body:
        text(ax, x + 1.5, y + 2.7, body, 7.0, FAINT, font=fp, va="center")

def chip(ax, x, y, w, h, en, zh, accent, code=None):
    rrect(ax, x, y, w, h, fc=PANEL, ec=HAIR, lw=0.9, rad=0.9, z=2)
    ax.add_patch(Circle((x + 2.4, y + h - 2.4), 0.7, fc=accent, ec="none", zorder=3))
    text(ax, x + 4.2, y + h - 2.6, en, 9.6, INK, font=fpb, va="center")
    if zh:
        text(ax, x + 1.6, y + 2.3, zh, 7.6, MUTE, font=fp, va="center")
    if code:
        text(ax, x + w - 1.6, y + h - 2.5, code, 6.2, accent, font=fpm, ha="right", va="center")

def stratum(ax, ytop, ybot, code, en, zh, accent):
    yc = (ytop + ybot) / 2
    ax.add_patch(Rectangle((11.6, ybot + 0.6), 0.5, (ytop - ybot) - 1.2, fc=accent, ec="none", zorder=2))
    text(ax, 10.6, yc + 2.4, code, 7.2, accent, font=fpm, ha="right", va="center")
    text(ax, 10.6, yc - 0.2, en, 8.6, INK, font=fpb, ha="right", va="center")
    text(ax, 10.6, yc - 3.0, zh, 7.2, MUTE, font=fp, ha="right", va="center")

def arrow(ax, p0, p1, color=FAINT, lw=1.1, z=4, style="-|>", rad=0.0, alpha=1.0, mut=11):
    a = FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=mut,
                        lw=lw, color=color, zorder=z, alpha=alpha,
                        connectionstyle=f"arc3,rad={rad}",
                        shrinkA=2, shrinkB=2)
    ax.add_patch(a); return a

def dchevron(ax, xc, y, color=FAINT):
    ax.plot([xc - 1.0, xc, xc + 1.0], [y + 0.9, y - 0.9, y + 0.9],
            color=color, lw=1.2, zorder=4, solid_capstyle="round")

def header(ax, plate, en, zh, meta_right):
    spaced(ax, 12, H - 7.0, "CAREER", 27, INK, fpb, 5.0)
    ax.add_patch(Circle((78.6, H - 7.2), 0.85, fc=AMBER, ec="none", zorder=6))
    spaced(ax, 81.5, H - 7.0, "HELPER", 27, MUTE, fp, 5.0)
    text(ax, 12.3, H - 12.4, en, 11, INK, font=fpb)
    text(ax, 12.3, H - 16.0, zh, 9.2, MUTE, font=fp)
    # plate stamp top-right
    rrect(ax, 126, H - 17.0, 31, 11.6, fc=PANEL2, ec=HAIR, lw=0.8, rad=0.9, z=2)
    text(ax, 128, H - 8.0, plate, 8.4, AMBER, font=fpb, va="center")
    for i, line in enumerate(meta_right):
        text(ax, 128, H - 11.4 - i * 2.7, line, 6.6, MUTE, font=fpm, va="center")
    ax.plot([12, 157], [H - 18.4, H - 18.4], color=HAIR, lw=0.8, zorder=2)

def footer(ax, note):
    ax.plot([12, 157], [5.6, 5.6], color=HAIR, lw=0.8, zorder=2)
    text(ax, 12, 3.6, note, 6.6, FAINT, font=fpm)
    text(ax, 157, 3.6, "黄德臻 / JOHNSON HUANG", 6.6, FAINT, font=fp, ha="right")
    text(ax, 130, 3.6, "SCHEMATIC CONSTELLATION ·", 6.6, FAINT, font=fpm, ha="right")

def legend_dot(ax, x, y, color, en, zh):
    ax.add_patch(Circle((x, y), 0.7, fc=color, ec="none", zorder=5))
    text(ax, x + 1.8, y + 0.15, en, 7.4, INK, font=fpb, va="center")
    text(ax, x + 1.8, y - 2.2, zh, 6.6, MUTE, font=fp, va="center")

# =========================================================================== PLATE I
def plate_architecture(pdf):
    fig, ax = new_page(); grid(ax)
    header(ax, "PLATE I / 交付架构",
           "DELIVERY ARCHITECTURE — a closed-loop job-search agent",
           "交付架构 · 端到端找工作智能体闭环（记忆 / 简历 / 项目 / 题库 / 多渠道 / 混合决策）",
           ["PLATE  I.ARCH", "REV  2026.06", "OPER  hdz"])

    xL, xR = 14.0, 122.0           # main stack horizontal span
    railx = 126.0; railw = 31.0    # right rail

    # ---- stratum A : ingestion
    aT, aB = 78.0, 70.0
    stratum(ax, aT, aB, "L1", "INGEST", "渠道接入", BLUE)
    ch_w = (xR - xL - 5 * 1.6) / 6.0
    chans = [("Boss 直聘", "mcp-bosszp · 扫码", "QR+greet"),
             ("mcp-jobs", "猎聘/智联/51job", "npx · TS"),
             ("JobsDB", "Jobstreet · Apify", "HK+SEA"),
             ("猎头 Headhunter", "邮件 + 微信", "manual"),
             ("OfferToday", "海外内推", "adapter"),
             ("猎聘 Liepin", "直连/聚合", "search")]
    for i, (en, zh, code) in enumerate(chans):
        cx = xL + i * (ch_w + 1.6)
        chip(ax, cx, aB, ch_w, aT - aB, en, zh, BLUE, code)

    # ---- normalize bus
    busy = 66.5
    rrect(ax, xL, busy, xR - xL, 2.6, fc=PANEL2, ec=HAIR, lw=0.8, rad=0.8, z=2)
    text(ax, (xL + xR) / 2, busy + 1.3, "NORMALIZE → unified JobPosting schema  ·  归一化为统一职位模型",
         7.4, TEAL, font=fp, ha="center", va="center")
    for i in range(6):
        dchevron(ax, xL + ch_w / 2 + i * (ch_w + 1.6), 68.7, color=FAINT)

    # ---- stratum C : core services
    cT, cB = 63.0, 50.0
    stratum(ax, cT, cB, "L2", "SERVICES", "核心服务", TEAL)
    sv_w = (xR - xL - 4 * 1.6) / 5.0
    svs = [("Matcher", "匹配引擎 · JD↔画像打分", "score"),
           ("Resume Tailor", "简历裁剪 · 岗位定制", "diff"),
           ("Project Boot", "项目孵化 · 从0起项目", "scaffold"),
           ("Interview Bank", "面试题库 · 个人+网络+公司", "RAG"),
           ("Company Intel", "公司情报 · 背景研究", "web")]
    for i, (en, zh, code) in enumerate(svs):
        cx = xL + i * (sv_w + 1.6)
        card(ax, cx, cB, sv_w, cT - cB, en, zh, TEAL, code, en_size=10.4, zh_size=7.4)

    # ---- stratum D : memory & stores
    dT, dB = 47.0, 34.0
    stratum(ax, dT, dB, "L3", "MEMORY", "记忆存储", GREEN)
    mm_w = (xR - xL - 2 * 1.6) / 3.0
    mms = [("State Store", "SQLite · 进展/投递/联系人/事件", "sqlite"),
           ("Vector Store", "FAISS / Qdrant · JD与题库语义", "ann"),
           ("Asset Store", "简历变体 / 项目集 / 画像", "files")]
    for i, (en, zh, code) in enumerate(mms):
        cx = xL + i * (mm_w + 1.6)
        card(ax, cx, dB, mm_w, dT - dB, en, zh, GREEN, code, en_size=10.6, zh_size=7.6)

    # ---- stratum E : agent orchestrator
    eT, eB = 31.0, 18.0
    stratum(ax, eT, eB, "L4", "AGENT", "智能体编排", VIOLET)
    rrect(ax, xL, eB, xR - xL, eT - eB, fc="#121A30", ec=VIOLET, lw=1.0, rad=1.0, z=1.6)
    text(ax, xL + 2, eT - 2.6, "ORCHESTRATOR  ·  编排器", 9.4, VIOLET, font=fpb, va="center")
    text(ax, xL + 2, eT - 5.4, "discover → score → shortlist → tailor → draft → GATE → send → log",
         7.2, MUTE, font=fpm, va="center")
    # inner: policy + approval gate
    gp_w = (xR - xL - 4 * 1.6) / 3.0
    inner_y = eB + 1.3; inner_h = 6.3
    card(ax, xL + 1.6, inner_y, gp_w, inner_h, "Hybrid Policy", "混合决策 · 按渠道配置", VIOLET, "per-chan", en_size=9.6, zh_size=7.0, fc=PANEL)
    card(ax, xL + 1.6 + gp_w + 1.6, inner_y, gp_w, inner_h, "Approval Queue", "人工确认队列 · 高风险渠道", ROSE, "gate", en_size=9.6, zh_size=7.0, fc=PANEL)
    card(ax, xL + 1.6 + 2 * (gp_w + 1.6), inner_y, gp_w, inner_h, "WeChat Handoff", "留微信 · 转人工对接", AMBER, "wx", en_size=9.6, zh_size=7.0, fc=PANEL)

    # ---- stratum F : interfaces
    fT, fB = 15.0, 7.6
    stratum(ax, fT, fB, "L5", "SURFACE", "交互界面", AMBER)
    if_w = (xR - xL - 2 * 1.6) / 3.0
    ifs = [("CLI", "命令行 · 本地操作", "typer"),
           ("Dashboard", "进展看板 · FastAPI", "web"),
           ("MCP Server", "接入 Claude Desktop", "mcp")]
    for i, (en, zh, code) in enumerate(ifs):
        cx = xL + i * (if_w + 1.6)
        chip(ax, cx, fB, if_w, fT - fB, en, zh, AMBER, code)

    # ---- inter-stratum descent chevrons (center)
    for yy in [69.4, 49.2, 33.2, 17.0]:
        dchevron(ax, (xL + xR) / 2, yy, color=VIOLET)

    # ---- right rail : LLM + operator + legend + loop
    # LLM gateway
    rrect(ax, railx, 64.0, railw, 14.0, fc="#15172E", ec=VIOLET, lw=1.0, rad=1.0, z=2)
    text(ax, railx + 2, 75.6, "LLM GATEWAY", 9.6, VIOLET, font=fpb, va="center")
    text(ax, railx + 2, 72.4, "GPT · $1000/day 额度", 7.6, INK, font=fp, va="center")
    text(ax, railx + 2, 69.4, "OpenAI-compatible · 预算守门", 6.8, MUTE, font=fp, va="center")
    text(ax, railx + 2, 66.4, "tailor / match / Q-gen / intel", 6.6, FAINT, font=fpm, va="center")
    arrow(ax, (railx, 71.0), (xR + 0.4, 56.5), color=VIOLET, lw=1.0, rad=-0.18, alpha=0.9)

    # operator
    rrect(ax, railx, 44.0, railw, 17.0, fc="#1A1530", ec=AMBER, lw=1.0, rad=1.0, z=2)
    text(ax, railx + 2, 58.6, "OPERATOR · 你", 9.6, AMBER, font=fpb, va="center")
    text(ax, railx + 2, 55.4, "黄德臻 / Johnson Huang", 7.4, INK, font=fp, va="center")
    text(ax, railx + 2, 52.4, "目标 TARGET  $150k+/yr", 7.2, INK, font=fpb, va="center")
    text(ax, railx + 2, 49.6, "深圳 · 香港 · 美国", 6.9, MUTE, font=fp, va="center")
    text(ax, railx + 2, 46.8, "互联网 / AI / 量化×AI", 6.9, MUTE, font=fp, va="center")
    arrow(ax, (railx + railw / 2, 44.0), (railx + railw / 2 - 1, 25.5), color=AMBER, lw=1.0, rad=0.0, alpha=0.9)
    arrow(ax, (xR + 0.4, 24.0), (railx, 47.0), color=ROSE, lw=1.0, rad=0.20, alpha=0.85)

    # policy legend
    rrect(ax, railx, 25.0, railw, 16.0, fc=PANEL2, ec=HAIR, lw=0.8, rad=1.0, z=2)
    text(ax, railx + 2, 38.6, "HYBRID POLICY · 混合决策", 8.2, INK, font=fpb, va="center")
    legend_dot(ax, railx + 3, 34.0, GREEN, "AUTO", "低风险 · 邮件/官网")
    legend_dot(ax, railx + 3, 30.0, AMBER, "HUMAN-IN-LOOP", "高风险 · Boss/微信")
    legend_dot(ax, railx + 3, 26.4, FAINT, "OFF", "暂停渠道")

    # closed loop note
    rrect(ax, railx, 7.6, railw, 15.0, fc=PANEL2, ec=HAIR, lw=0.8, rad=1.0, z=2)
    text(ax, railx + 2, 20.2, "CLOSED LOOP · 闭环", 8.2, TEAL, font=fpb, va="center")
    for i, s in enumerate(["① 发现 discover", "② 匹配 score", "③ 定制 tailor", "④ 触达 outreach", "⑤ 闭环 log→memory"]):
        text(ax, railx + 2.4, 16.6 - i * 2.4, s, 6.8, MUTE, font=fp, va="center")

    # feedback writeback arc (far left)
    arrow(ax, (6.4, 11.0), (6.4, 74.0), color=TEAL, lw=1.0, rad=0.0, alpha=0.55)
    tfb = text(ax, 4.6, 42.0, "FEEDBACK · 记忆回写", 6.6, TEAL, font=fp, ha="center", va="center", z=6)
    tfb.set_rotation(90)

    footer(ax, "FIG.I  DELIVERY ARCHITECTURE  ·  L1 INGEST → L2 SERVICES → L3 MEMORY → L4 AGENT → L5 SURFACE")
    pdf.savefig(fig, facecolor=BG); fig.savefig(os.path.join(OUT, "plate_1_architecture.png"), dpi=200, facecolor=BG)
    plt.close(fig)

# =========================================================================== PLATE II
def plate_evolution(pdf):
    fig, ax = new_page(); grid(ax)
    header(ax, "PLATE II / 演进路线",
           "EVOLUTION ROADMAP — from assisted MVP to a self-improving edge",
           "演进路线 · 从人工辅助 MVP 到多智能体，再到自进化的量化×AI 优势",
           ["PLATE  II.EVO", "HORIZON  18mo", "GOAL  $150k+"])

    phases = [
        ("P0", "MVP · 当前", "Q3 2026", GREEN,
         ["渠道适配器接入", "简历裁剪 + 记忆库", "题库初始化 Agent/RAG", "决策=人工确认"],
         "ASSISTED 人工辅助", 90),
        ("P1", "AUTOMATION · 自动化", "Q4 2026", TEAL,
         ["每日定时发现/打分", "自动裁剪 + 起草触达", "进展看板上线", "低风险渠道自动"],
         "SCHEDULED 定时闭环", 112),
        ("P2", "MULTI-AGENT · 多智能体", "H1 2027", VIOLET,
         ["侦察/匹配/写手/谈判 分工", "公司情报 RAG", "项目孵化补短板", "反思与质量门"],
         "ORCHESTRATED 编排协作", 135),
        ("P3", "SELF-IMPROVING · 自进化", "H2 2027", AMBER,
         ["结果回馈调匹配/简历", "量化×AI 项目组合", "Offer 谈判分析", "$150k+ 达成"],
         "ADAPTIVE 自适应优势", 152),
    ]

    xs = [16, 50, 84, 118]
    colw = 30.0
    cardB, cardT = 24.0, 66.0

    # income trajectory across the top (the ascent lives here)
    ax.plot([12, 120], [85.0, 85.0], color=HAIR, lw=0.7, zorder=1)
    text(ax, 12, 87.0, "INCOME TRAJECTORY · 收入轨迹 (USD/yr)  ·  now $90k → goal $150k+", 7.4, AMBER, font=fp)
    pts = []
    for i, ph in enumerate(phases):
        inc = ph[6]
        px = xs[i] + colw / 2
        py = 68.0 + (inc - 90) / (152 - 90) * 10.0
        pts.append((px, py, inc))
    for i in range(len(pts) - 1):
        arrow(ax, (pts[i][0], pts[i][1]), (pts[i + 1][0], pts[i + 1][1]),
              color=AMBER, lw=1.5, rad=-0.10, style="-|>", z=4, alpha=0.95)
    for (px, py, inc) in pts:
        ax.add_patch(Circle((px, py), 0.95, fc=AMBER, ec=BG, lw=0.9, zorder=6))
        text(ax, px, py + 2.8, f"${inc}k", 9.0, INK, font=fpb, ha="center", va="center")

    # uniform phase cards
    for i, (code, en, q, color, items, tag, inc) in enumerate(phases):
        x = xs[i]
        rrect(ax, x, cardB, colw, cardT - cardB, fc=PANEL2, ec=HAIR, lw=0.9, rad=1.1, z=1.6)
        rrect(ax, x, cardT - 9.0, colw, 9.0, fc=PANEL, ec=color, lw=1.1, rad=1.0, z=2)
        text(ax, x + 2.4, cardT - 4.6, code, 14, color, font=fpb, va="center")
        text(ax, x + 9.4, cardT - 3.4, en, 8.6, INK, font=fpb, va="center")
        text(ax, x + 9.4, cardT - 6.6, q, 7.0, MUTE, font=fpm, va="center")
        for j, it in enumerate(items):
            yy = cardT - 12.6 - j * 4.4
            ax.add_patch(Circle((x + 2.8, yy + 0.1), 0.5, fc=color, ec="none", zorder=4))
            text(ax, x + 4.6, yy, it, 7.4, MUTE, font=fp, va="center")
        rrect(ax, x + 1.2, cardB + 1.4, colw - 2.4, 4.6, fc="#121A30", ec=color, lw=0.9, rad=0.8, z=2)
        text(ax, x + colw / 2, cardB + 3.7, tag, 7.4, color, font=fpb, ha="center", va="center")
        if i < 3:
            arrow(ax, (x + colw, cardT - 4.5), (xs[i + 1], cardT - 4.5), color=FAINT, lw=1.0, z=3)

    # autonomy ladder note (bottom)
    rrect(ax, 16, 8.0, 141, 7.6, fc=PANEL2, ec=HAIR, lw=0.8, rad=1.0, z=2)
    text(ax, 18, 12.6, "CAPABILITY LADDER · 能力阶梯", 8.0, TEAL, font=fpb, va="center")
    rungs = "autonomy →  single-call  ·  scheduled loop  ·  multi-agent  ·  outcome-tuned self-improvement"
    text(ax, 18, 9.6, rungs, 7.4, MUTE, font=fpm, va="center")

    footer(ax, "FIG.II  EVOLUTION ROADMAP  ·  P0 ASSISTED → P1 SCHEDULED → P2 ORCHESTRATED → P3 ADAPTIVE")
    pdf.savefig(fig, facecolor=BG); fig.savefig(os.path.join(OUT, "plate_2_evolution.png"), dpi=200, facecolor=BG)
    plt.close(fig)

# =========================================================================== PLATE III
def plate_deployment(pdf):
    fig, ax = new_page(); grid(ax)
    header(ax, "PLATE III / 落地部署",
           "DEPLOYMENT PLAN — two BWH nodes, an LLM budget, one operator",
           "落地部署 · 两台 BWH 服务器 + GPT 额度 + 单人运营 · Docker 编排 · 私网互联",
           ["PLATE  III.DEP", "NODES  2×BWH", "BUDGET  $1k/d"])

    # ---- Node A : control plane
    ax_x, ax_y, ax_w, ax_h = 14, 28, 56, 48
    rrect(ax, ax_x, ax_y, ax_w, ax_h, fc="#101A2F", ec=BLUE, lw=1.2, rad=1.4, z=1.6)
    text(ax, ax_x + 3, ax_y + ax_h - 3.4, "BWH · NODE A", 11.5, BLUE, font=fpb, va="center")
    text(ax, ax_x + 3, ax_y + ax_h - 6.8, "控制面 CONTROL PLANE", 8.2, MUTE, font=fp, va="center")
    text(ax, ax_x + ax_w - 2.5, ax_y + ax_h - 3.4, "docker-compose", 6.8, FAINT, font=fpm, ha="right", va="center")
    a_services = [("api", "FastAPI 看板/审批", BLUE),
                  ("orchestrator", "Agent 编排 + 预算守门", VIOLET),
                  ("scheduler", "cron 每日流水线", TEAL),
                  ("db", "SQLite 卷 · 进展/投递", GREEN),
                  ("vector", "Qdrant/FAISS 语义库", GREEN),
                  ("mcp-server", "Claude Desktop 接入", AMBER)]
    sw = (ax_w - 4 - 1 * 2.0) / 2.0
    for i, (en, zh, color) in enumerate(a_services):
        r, c = divmod(i, 2)
        cx = ax_x + 2.5 + c * (sw + 2.0)
        cy = ax_y + ax_h - 17.0 - r * 12.0
        card(ax, cx, cy, sw, 8.0, en, zh, color, en_size=9.4, zh_size=7.0, fc=PANEL)

    # ---- Node B : edge / scraping
    bx_x, bx_y, bx_w, bx_h = 90, 28, 56, 48
    rrect(ax, bx_x, bx_y, bx_w, bx_h, fc="#161226", ec=ROSE, lw=1.2, rad=1.4, z=1.6)
    text(ax, bx_x + 3, bx_y + bx_h - 3.4, "BWH · NODE B", 11.5, ROSE, font=fpb, va="center")
    text(ax, bx_x + 3, bx_y + bx_h - 6.8, "采集面 EDGE / SCRAPING", 8.2, MUTE, font=fp, va="center")
    text(ax, bx_x + bx_w - 2.5, bx_y + bx_h - 3.4, "isolated", 6.8, FAINT, font=fpm, ha="right", va="center")
    b_services = [("boss-mcp", "Playwright 扫码登录", ROSE),
                  ("mcp-jobs", "npx TS 聚合", BLUE),
                  ("jobstreet", "Apify MCP 远程", TEAL),
                  ("browser-pool", "无头浏览器工人", VIOLET),
                  ("proxy", "IP 轮换 / 限流", AMBER),
                  ("vault", "Cookie / 凭据隔离", GREEN)]
    for i, (en, zh, color) in enumerate(b_services):
        r, c = divmod(i, 2)
        cx = bx_x + 2.5 + c * (sw + 2.0)
        cy = bx_y + bx_h - 17.0 - r * 12.0
        card(ax, cx, cy, sw, 8.0, en, zh, color, en_size=9.4, zh_size=7.0, fc=PANEL)

    # private link A <-> B
    arrow(ax, (ax_x + ax_w, ax_y + ax_h / 2), (bx_x, bx_y + bx_h / 2), color=TEAL, lw=1.3, style="<|-|>", rad=0.0, z=4)
    rrect(ax, 71.0, ax_y + ax_h / 2 - 2.4, 18.0, 5.0, fc=BG, ec=HAIR, lw=0.8, rad=0.8, z=4)
    text(ax, 80.0, ax_y + ax_h / 2 + 0.1, "WireGuard 私网", 7.0, TEAL, font=fp, ha="center", va="center", z=5)

    # ---- LLM cloud (top center)
    rrect(ax, 58, 80, 44, 12.5, fc="#15172E", ec=VIOLET, lw=1.1, rad=1.2, z=2)
    text(ax, 60, 89.6, "LLM CLOUD · GPT $1000/day", 9.6, VIOLET, font=fpb, va="center")
    text(ax, 60, 86.2, "OpenAI-compatible endpoint · 预算守门 budget governor", 7.0, MUTE, font=fp, va="center")
    text(ax, 60, 83.0, "tailor · match · interview-gen · company-intel", 6.8, FAINT, font=fpm, va="center")
    arrow(ax, (70, 80), (ax_x + ax_w * 0.6, ax_y + ax_h), color=VIOLET, lw=1.1, rad=0.12, alpha=0.9)

    # ---- Operator + WeChat (left bottom)
    rrect(ax, 14, 7.6, 30, 15.0, fc="#1A1530", ec=AMBER, lw=1.1, rad=1.1, z=2)
    text(ax, 16, 20.0, "OPERATOR · 你", 9.2, AMBER, font=fpb, va="center")
    text(ax, 16, 16.8, "笔记本 + 审批面板", 7.2, INK, font=fp, va="center")
    text(ax, 16, 13.8, "reverse proxy + auth", 6.8, MUTE, font=fpm, va="center")
    text(ax, 16, 10.8, "微信对接 WeChat handoff", 7.0, AMBER, font=fp, va="center")
    arrow(ax, (29, 22.6), (ax_x + 12, ax_y), color=AMBER, lw=1.0, rad=-0.15, alpha=0.9)

    # ---- internet cloud (right bottom)
    rrect(ax, 116, 7.6, 30, 15.0, fc=PANEL2, ec=HAIR, lw=1.0, rad=1.1, z=2)
    text(ax, 118, 20.0, "INTERNET · 招聘平台", 9.0, INK, font=fpb, va="center")
    text(ax, 118, 16.8, "Boss/猎聘/JobsDB...", 7.2, MUTE, font=fp, va="center")
    text(ax, 118, 13.8, "via proxy · rate-limited", 6.8, FAINT, font=fpm, va="center")
    text(ax, 118, 10.8, "合规与限频 ToS-aware", 7.0, ROSE, font=fp, va="center")
    arrow(ax, (bx_x + bx_w * 0.5, bx_y), (131, 22.6), color=ROSE, lw=1.0, rad=0.15, alpha=0.9)

    # ---- daily pipeline strip (center bottom)
    rrect(ax, 48, 7.6, 64, 15.0, fc=PANEL2, ec=HAIR, lw=0.9, rad=1.1, z=2)
    text(ax, 50, 20.2, "DAILY CRON · 每日流水线", 8.4, TEAL, font=fpb, va="center")
    steps = [("09:00", "discover 发现"), ("10:00", "score 打分"), ("12:00", "tailor+draft 定制"), ("—", "GATE 审批"), ("18:00", "digest 日报")]
    sx = 50
    for i, (tm, lab) in enumerate(steps):
        text(ax, sx, 16.6, tm, 6.8, AMBER, font=fpm, va="center")
        text(ax, sx, 13.6, lab, 6.8, MUTE, font=fp, va="center")
        if i < len(steps) - 1:
            arrow(ax, (sx + 9.6, 14.8), (sx + 12.0, 14.8), color=FAINT, lw=0.9, z=4)
        sx += 12.4

    footer(ax, "FIG.III  DEPLOYMENT  ·  NODE A control plane  ·  NODE B isolated edge  ·  LLM budget governor  ·  daily cron")
    pdf.savefig(fig, facecolor=BG); fig.savefig(os.path.join(OUT, "plate_3_deployment.png"), dpi=200, facecolor=BG)
    plt.close(fig)

# ----------------------------------------------------------------------------- main
if __name__ == "__main__":
    HERE = os.path.dirname(os.path.abspath(__file__))
    OUT = os.path.abspath(os.path.join(HERE, "..", "docs", "architecture"))
    os.makedirs(OUT, exist_ok=True)
    pdf_path = os.path.join(OUT, "career_helper_architecture.pdf")
    with PdfPages(pdf_path) as pdf:
        plate_architecture(pdf)
        plate_evolution(pdf)
        plate_deployment(pdf)
    print("wrote", pdf_path)
