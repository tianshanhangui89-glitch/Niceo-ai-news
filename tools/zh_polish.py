#!/usr/bin/env python3
"""Chinese display helpers: detect leftover English, polish machine translation."""
from __future__ import annotations

import re

# Longer phrases first.
GLOSSARY: list[tuple[str, str]] = [
    ("免培训场景编辑", "无需训练的场景编辑"),
    ("免培训", "无需训练"),
    ("无需培训", "无需训练"),
    ("垃圾收集器", "垃圾回收器"),
    ("垃圾收集", "垃圾回收"),
    ("无需垃圾回收器", "无需垃圾回收器"),
    ("软件支架", "软件脚手架"),
    ("软件脚手架架", "软件脚手架"),
    ("向左移动", "提前测试（左移）"),
    ("shifting left", "提前测试"),
    ("5 星级回忆", "五星思念"),
    ("5星级回忆", "五星思念"),
    ("五星级回忆", "五星思念"),
    ("4 星级回忆", "四星思念"),
    ("4星级回忆", "四星思念"),
    ("回忆愿望池", "思念许愿池"),
    ("本机或 WebAssembly", "原生代码或 WebAssembly"),
    ("本机或WebAssembly", "原生代码或 WebAssembly"),
    ("出色的本机代码", "高效的原生代码"),
    ("本机代码", "原生代码"),
    ("编译为出色的本机", "编译为高效的原生"),
    ("开放AI", "OpenAI"),
    ("开放 AI", "OpenAI"),
    ("开放源码", "开源"),
    ("克劳德·奥普斯", "Claude Opus"),
    ("克劳德·人工智能", "Claude"),
    ("克劳德代码", "Claude Code"),
    ("克劳德", "Claude"),
    ("赫尔墨斯代理", "Hermes Agent"),
    ("赫尔墨斯", "Hermes"),
    ("赫尔姆斯探员", "Hermes Agent"),
    ("气温编码", "氛围编程"),
    ("Vibe 编码", "氛围编程"),
    ("氛围编码", "氛围编程"),
    ("大赦国际", "Anthropic"),
    ("人择机", "Anthropic"),
    ("人择智能", "Anthropic"),
    ("思维机器", "Thinking Machines"),
    ("法学硕士", "LLM"),
    ("光标插件", "Cursor 插件"),
    ("格兰诺拉麦片", "Granola"),
    ("人类分析", "Artificial Analysis"),
    ("人工分析编码", "Artificial Analysis 编码"),
    ("开放重量", "开放权重"),
    ("开放权重模型", "开放权重模型"),
    ("智能代理", "智能体"),
    ("Love and Deepspace", "《爱与深空》"),
    ("爱和深空", "《爱与深空》"),
    ("联合王国", "英国"),
    ("川普", "特朗普"),
    ("特alump", "特朗普"),
    # Round3 term corrections (keep in sync with apply_round3.py)
    ("多模式", "多模态"),
    ("令牌", "token"), ("代币", "token"), ("托肯", "token"),
    ("变压器", "Transformer"),
    ("智能代理", "智能体"), ("人工智能体", "AI 智能体"), ("AI 特工", "AI 智能体"),
    ("特工", "智能体"), ("代理人", "智能体"),
    ("开发人员", "开发者"), ("帐户", "账户"),
    ("视觉语言", "视觉-语言"), ("系统一", "System One"),
    ("机器人使用", "机器人操作"), ("作为法官", "作为裁判"),
    ("打字语音", "语音"), ("移动它的提示会发生变化", "移动提示时，行为会随之变化"),
    ("安全带", "Harness"), ("马林巴琴", "Marimba"), ("线束", "运行框架"),
]


def has_cjk(s: str | None) -> bool:
    return any("\u4e00" <= c <= "\u9fff" for c in (s or ""))


def cjk_count(s: str | None) -> int:
    return sum(1 for c in (s or "") if "\u4e00" <= c <= "\u9fff")


def latin_count(s: str | None) -> int:
    return sum(1 for c in (s or "") if ("a" <= c.lower() <= "z"))


def paper_title_needs_zh(title: str | None) -> bool:
    t = (title or "").strip()
    body = t.split("｜", 1)[-1] if "｜" in t else t
    body = re.sub(r"^论文[｜|:：]\s*", "", body)
    if not body:
        return True
    return cjk_count(body) < 4 and latin_count(body) >= 8


def paper_summary_needs_zh(summary: str | None) -> bool:
    s = summary or ""
    if "英文摘要" in s:
        return True
    m = re.search(r"(AI 摘要：|中文摘要：|摘要：)(.*)", s)
    body = m.group(2) if m else s
    if latin_count(body) >= 40 and cjk_count(body) < 12:
        return True
    return False


def looks_garbled(s: str | None) -> bool:
    t = s or ""
    if not t:
        return False
    if any("\u3040" <= c <= "\u30ff" or "\u0600" <= c <= "\u06ff" for c in t):
        return True
    if re.search(r"[)）]{6,}|[=]{6,}|气候变化 气候|开放源ồ|进得的 进得的", t):
        return True
    if latin_count(t) >= 40 and latin_count(t) > cjk_count(t):
        return True
    return False


def polish_news_zh(text: str | None) -> str:
    s = polish_zh(text)
    for a, b in (
        ("人工人工智能体", "AI 智能体"),
        ("人工智能体", "AI 智能体"),
        ("AI 特工", "AI 智能体"),
        ("开发人员", "开发者"),
        ("帐户", "账户"),
        ("爆炸式增长", "快速增长"),
        ("衷心的信息", "诚恳的话"),
        ("衷心的", "诚恳的"),
    ):
        s = s.replace(a, b)
    return s


def polish_zh(text: str | None) -> str:
    s = text or ""
    if not s:
        return s
    # Protect 样本 / 机器人 so bare 本机->原生 never splits them (零样本机器人).
    s = s.replace("样本", "@@SAMPLE@@").replace("机器人", "@@ROBOT@@")
    for a, b in GLOSSARY:
        if a in s:
            s = s.replace(a, b)
    s = s.replace("@@SAMPLE@@", "样本").replace("@@ROBOT@@", "机器人")
    s = s.replace("《《", "《").replace("》》", "》")
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


PAPER_PHRASES: list[tuple[str, str]] = [
    ("最近的决策模型，或系统一模型，是LLM训练来判断的", "近来的决策模型，也就是 System One 模型，是训练来做判断的 LLM"),
    ("跨机器人使用代理的异构模拟器扩展强化学习", "在异构模拟器上扩展机器人操作智能体的强化学习"),
    ("审计LLM作为法官在决策模型中的偏见", "审计决策模型中「LLM 作为裁判」的偏见"),
    ("审计LLM作为法官", "审计 LLM 作为裁判"),
    ("LLM作为法官", "LLM 作为裁判"),
    ("LLM 作为法官", "LLM 作为裁判"),
    ("机器人使用代理", "机器人操作智能体"),
    ("机器人使用智能体", "机器人操作智能体"),
    ("机器人使用", "机器人操作"),
    ("作为法官的扩散", "作为裁判的扩散"),
    ("硬样本条件装饰相关注意力", "硬样本条件去相关注意力"),
    ("最近的决策模型，或System One 模型，是训练来做判断的 LLM", "近来的决策模型，也就是 System One 模型，是训练来做判断的 LLM"),
    ("最近的决策模型，或 System One 模型，是训练来做判断的 LLM", "近来的决策模型，也就是 System One 模型，是训练来做判断的 LLM"),
    ("系统一模型", "System One 模型"),
    ("马林巴琴", "Marimba"),
    ("多模式", "多模态"),
    ("令牌", "token"), ("代币", "token"),
    ("变压器", "Transformer"),
    ("智能代理", "智能体"), ("特工", "智能体"), ("代理人", "智能体"),
    ("视觉语言", "视觉-语言"), ("系统一", "System One"),
    ("打字语音", "语音"), ("移动它的提示会发生变化", "移动提示时，行为会随之变化"),
    ("安全带", "Harness"),
    ("零射击", "零样本"),
    ("本机机器人使用代理", "原生机器人操作智能体"),
    ("本机机器人", "原生机器人操作模型"),
    ("以线束为中心", "以运行框架为中心"),
    ("代理线束", "智能体运行框架"),
    ("是LLM训练来判断的", "是训练来做判断的 LLM"),
    ("法学硕士", "LLM"),
]


def polish_paper_zh(text: str | None, origin: str | None = None) -> str:
    s = polish_zh(text)
    src = origin or ""
    for a, b in PAPER_PHRASES:
        if a in s:
            s = s.replace(a, b)
    # Round3: unconditional term fixes (origin/abstract case-insensitive checks below are
    # fallbacks only; the PAPER_PHRASES pass above already handles most).
    s = s.replace("多模式", "多模态").replace("变压器", "Transformer")
    s = s.replace("令牌", "token").replace("代币", "token")
    s = s.replace("免培训", "无需训练").replace("无需培训", "无需训练")
    s = s.replace("机器人使用代理", "机器人操作智能体").replace("机器人使用", "机器人操作")
    # Protect 样本/机器人 before bare 本机->原生 (zero-shot robot-Use bug).
    s = s.replace("样本", "@@SAMPLE@@").replace("机器人", "@@ROBOT@@")
    s = s.replace("本机", "原生").replace("系统一", "System One").replace("线束", "运行框架")
    s = s.replace("@@SAMPLE@@", "样本").replace("@@ROBOT@@", "机器人")
    s = s.replace("法学硕士", "LLM").replace("作为法官", "作为裁判")
    if "LLM" in src or "Large Language" in src:
        s = s.replace("法学硕士", "LLM")
    if "transformer" in src.lower():
        s = s.replace("变压器", "Transformer")
    if re.search(r"\btoken", src, re.I):
        s = s.replace("令牌", "token")
    if "training-free" in src.lower() or "Training Free" in src:
        s = s.replace("免培训", "无需训练").replace("无需培训", "无需训练")
    if "robot-use" in src.lower():
        s = s.replace("机器人使用代理", "机器人操作智能体")
    if "harness" in src.lower():
        s = s.replace("线束", "运行框架")
    if "system one" in src.lower():
        s = s.replace("系统一", "System One")
    return s


def paper_hook_zh(item: dict) -> str:
    topics = [str(x) for x in (item.get("topics") or [])]
    blob = " ".join(topics + [str(item.get("category") or ""), str(item.get("summary") or ""), str(item.get("hook") or "")])
    cat = ""
    for name in ("cs.AI", "cs.LG", "cs.CL"):
        if name in blob or name in topics:
            cat = name
            break
    source = str(item.get("source") or "")
    sid = str(item.get("id") or "")
    if source == "arXiv" or sid.startswith("arxiv-") or cat:
        if cat:
            return f"arXiv {cat} · 可开 alphaXiv 讨论"
        return "arXiv · 可开 alphaXiv 讨论"
    return "HF 日更论文 · 可开 alphaXiv 讨论"


def extract_paper_english(item: dict) -> tuple[str, str]:
    origin = (item.get("origin_title") or "").strip()
    title = (item.get("title") or "").strip()
    if not origin:
        origin = title.split("｜", 1)[-1].strip() if "｜" in title else title
        origin = re.sub(r"^论文[｜|:：]\s*", "", origin)
    summary = item.get("summary") or ""
    abstract = ""
    m = re.search(r"(?:英文摘要：|AI 摘要：|中文摘要：)(.*)$", summary)
    if m:
        abstract = m.group(1).strip().rstrip("…").rstrip(".")
    elif not has_cjk(summary):
        abstract = summary
    return origin, abstract


def paper_source_label(item: dict) -> str:
    src = item.get("source") or ""
    cat = item.get("category") or ""
    if src == "Hugging Face" or "HF" in cat or "Daily" in cat:
        return "Hugging Face Daily Papers（社区投票）"
    if cat in ("cs.AI", "cs.LG", "cs.CL"):
        return f"arXiv {cat}"
    if src == "arXiv":
        return "arXiv"
    return src or "论文"


def build_paper_summary(item: dict, zh_title: str, zh_abstract: str) -> str:
    origin = (item.get("origin_title") or "").strip()
    src = paper_source_label(item)
    abs_zh = (zh_abstract or "").strip() or "暂无中文摘要，请点原文核实。"
    if origin:
        return f"来源：{src}。中文题「{zh_title}」。原题「{origin}」。摘要：{abs_zh}"
    return f"来源：{src}。摘要：{abs_zh}"
