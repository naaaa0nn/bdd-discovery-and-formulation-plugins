#!/usr/bin/env python3
"""保存された業務知識の見出し、記法、参照を検査する。

基準資料: 同梱の assets/templates/business-knowledge.md と references/judgment.md。
入力: check は資料のパス一本、check-set は照合する資料のパス一本以上。
合格述語:
  表題を置かず、テンプレートと同じ章を同じ順に置く。固定の小見出し、概念ごとの
  三項目、行為ごとの七項目をテンプレートどおりに置く。各章と項目に本文か、
  状態遷移図では Mermaid、業務シナリオでは gherkin の中身がある。
  状態不変条件と業務シナリオの項目には、各章で一意の正整数の番号がある。
  前提、状態不変条件、状態、導出の項目名は相互に一意で、読点を含まない。
  行為名は行為と反応の章で一意。定型の参照行、判定の前提、判断の表および
  NOTE: Rule: の参照先は、それぞれに定めた項目名と一致する。判定の前提は循環しない。
  決定表および判断の表は、宣言した値と条件の組み合わせに、該当する行を一つずつ持つ。
  列挙の名前は一意で、値は空でなく相互に異なる。式の左辺は導出名と一致し、単位と丸めがある。
  業務シナリオは各 gherkin ブロックに When を高々一つ持ち、直下に式・列挙・決定表による値の定義を置かない。
  check-set では、状態不変条件、状態、導出の項目名を複数の資料が定義しない。
  前提にある相対リンクの先が存在しない場合は、未確認を出力する。
失敗時の診断: 違反は {"path", "detail", "howto"} の JSON を一行ずつ出力し、終了コード 1。
  引数が違うか資料を読めない場合は {"error"} と終了コード 2。
  未確認は {"unverified", "detail"} を出力し、違反が無ければ終了コード 0。
正例: 資料間で前提を参照する同梱 fixture と、型の異なる同梱見本。
反例: scripts/test-business-knowledge.sh の見出しや本文の欠け、番号の衝突、未定義の参照、
  決定表や判断の表の欠けや重なり、業務シナリオに置かれた値の定義。
意味評価として残す範囲: 本文が業務上の答え・根拠・境界を確定するか、該当なしの理由が妥当か、
  図と本文が一致するか、シナリオの具体値がその場面の判断に必要か、拒否の根拠を示すか。
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path


HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
STATE_SECTION = "状態"
SECTION_KINDS = {
    "外部との約束": "前提",
    "業務上の事実": STATE_SECTION,
}
ACTION_FIELD = re.compile(r"^\*\*([^*]+)\*\*(?:[ \t]+(.*))?$")
ITEM_SECTIONS = ["前提", "状態不変条件", STATE_SECTION, "導出"]
TABLE_SECTION = "行為と反応"
RULE_BASIS = "どの決まりによるか："
TABLE_HEADERS = ["いつ", "誰が", "何をすると", "何が起きる", "どの決まりによるか"]
REFUSED = "できない。"
ALWAYS = "いつでも"
NO_RULE = "—"
ANSWER = "答え"
ANY = "どれでも"
NEVER = re.compile(r"^起こらない（(.+)）$")
ACTION = re.compile(r"^(.*?)（([^（）]*)）$")
DECLARE = "拒む理由の示し方："
DECLARE_VALUES = {"当たったすべて", "欄の順で最初の一つ"}
FORMULA = "式："
PREREQ = "判定の前提："
ENUM = re.compile(r"^列挙：\s*(.+?)\s*=\s*(.+?)\s*$")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
ENGLISH_SUFFIX = re.compile(r"（[^（）]*）$")
SEPARATOR = re.compile(r"^\|?(\s*:?-+:?\s*\|)*\s*:?-+:?\s*\|?$")
SCENARIO_HEADING_START = re.compile(r"^業務シナリオ[0-9]")
SCENARIO_HEADING = re.compile(r"^業務シナリオ([0-9]+)　(\S.*)$")
INV_ANY = re.compile(r"^状態不変条件[0-9]")
INV = re.compile(r"^状態不変条件([0-9]+)　(\S.*)$")
RULE = re.compile(r"^\s*NOTE:\s*Rule:\s*(.+?)\s*$")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


@dataclass
class Problem:
    path: str
    detail: str
    howto: str

    def emit(self) -> str:
        return json.dumps(self.__dict__, ensure_ascii=False)


@dataclass
class Document:
    path: Path
    items: dict[str, dict[str, int]] = field(default_factory=lambda: {name: {} for name in ITEM_SECTIONS})
    premise_lines: list[str] = field(default_factory=list)
    answers: dict[str, set[str]] = field(default_factory=dict)
    prereqs: dict[str, list[tuple[int, list[str]]]] = field(default_factory=dict)
    declarations: list[str] = field(default_factory=list)
    enums: dict[str, list[str]] = field(default_factory=dict)


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def split_names(cell: str) -> list[str]:
    return [name.strip() for name in cell.split("、") if name.strip()]


def outside_fences(lines: list[str]) -> tuple[list[tuple[int, str]], list[tuple[int, str, list[str]]]]:
    """コードブロックの外の (行番号, 行) と、(開始行, 言語, 中身の行) のブロックを返す。"""
    prose: list[tuple[int, str]] = []
    found: list[tuple[int, str, list[str]]] = []
    fence: list[str] | None = None
    language = ""
    for number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith("```"):
                found.append((start, language, fence))
                fence = None
            else:
                fence.append(line)
            continue
        if stripped.startswith("```"):
            start, language, fence = number, stripped[3:].strip(), []
            continue
        prose.append((number, line))
    return prose, found


def heading_name(title: str) -> str:
    return title.split(" — ", 1)[0]


def heading_blocks(prose: list[tuple[int, str]], level: int) -> Iterator[tuple[int, str, list[tuple[int, str]]]]:
    headings = [(index, number, match.group(2)) for index, (number, line) in enumerate(prose)
                if (match := HEADING.match(line)) and len(match.group(1)) == level]
    for position, (index, number, title) in enumerate(headings):
        end = headings[position + 1][0] if position + 1 < len(headings) else len(prose)
        yield number, title, prose[index + 1:end]


def check_chapters(label: str, prose: list[tuple[int, str]], fences: list[tuple[int, str, list[str]]],
                   problems: list[Problem]) -> None:
    template = Path(__file__).resolve().parents[1] / "assets/templates/business-knowledge.md"
    text = HTML_COMMENT.sub("", template.read_text(encoding="utf-8"))
    template_prose, _ = outside_fences(text.splitlines())
    expected = {title: body for _, title, body in heading_blocks(template_prose, 1)}
    chapters = list(heading_blocks(prose, 1))
    if [title for _, title, _ in chapters] != list(expected):
        problems.append(Problem(f"{label}.sections", "章の見出しが指定の順序と一致しない",
                                f"`#` で「{'、'.join(expected)}」をこの順に置く"))
    if not chapters:
        return
    if any(line.strip() for number, line in prose if number < chapters[0][0]):
        problems.append(Problem(f"{label}.sections", "最初の章の前に本文がある", "最初の章から始める"))

    def check_fields(number: int, names: list[str], required: list[str]) -> None:
        if names != required:
            problems.append(Problem(f"{label}.line[{number}]", "必須項目の見出しが指定と一致しない",
                                    f"「{'、'.join(required)}」をこの順に置く"))

    def check_content(number: int, end: float, title: str, lines: list[tuple[int, str]],
                      code_language: str = "") -> None:
        has_prose = any(line.strip() and not HEADING.match(line) and not line.startswith(("    ", "\t"))
                        for _, line in lines)
        has_code = code_language and any(
            number < start < end and language == code_language and any(line.strip() for line in body)
            for start, language, body in fences
        )
        if not has_prose and not has_code:
            problems.append(Problem(f"{label}.line[{number}]", f"「{title}」の本文がない",
                                    "本文を書く。該当しなければ、その理由を書く"))

    for index, (number, title, lines) in enumerate(chapters):
        chapter = heading_name(title)
        end = chapters[index + 1][0] if index + 1 < len(chapters) else float("inf")
        items = list(heading_blocks(lines, 2))
        template_body = expected.get(title, [])
        required = [name for _, name, _ in heading_blocks(template_body, 2)
                    if not name.startswith("<") and not (SCENARIO_HEADING_START.match(name) or INV_ANY.match(name))]
        if required:
            check_fields(number, [heading_name(name) for _, name, _ in items], required)
        code = {"状態遷移": "mermaid", "業務シナリオ": "gherkin"}.get(chapter, "")
        check_content(number, end, chapter, lines, code)
        for item_index, (item_number, name, body) in enumerate(items):
            item_end = items[item_index + 1][0] if item_index + 1 < len(items) else end
            item_name = heading_name(name)
            code = "mermaid" if item_name == "状態遷移図" else ""
            if chapter == "業務シナリオ":
                code = "gherkin"
            check_content(item_number, item_end, item_name, body, code)
            fields = list(heading_blocks(body, 3))
            if chapter == "業務上の概念":
                required = [name for _, name, _ in heading_blocks(template_body, 3)]
                check_fields(item_number, [heading_name(field) for _, field, _ in fields], required)
            for field_number, field, content in fields:
                check_content(field_number, item_end, heading_name(field), content)
            if chapter == "行為と反応":
                required = [match.group(1) for _, line in template_body
                            if (match := ACTION_FIELD.fullmatch(line))]
                action_fields = [(field_number, match.group(1), match.group(2) or "")
                                 for field_number, line in body
                                 if (match := ACTION_FIELD.fullmatch(line)) and match.group(1) in required]
                check_fields(item_number, [field for _, field, _ in action_fields], required)
                for field_number, field, content in action_fields:
                    check_content(field_number, item_end, field, [(field_number, content)])


def check_document(path: Path, text: str, problems: list[Problem]) -> Document:
    label = str(path)
    document = Document(path)
    text = HTML_COMMENT.sub(lambda match: "\n" * match[0].count("\n"), text)
    prose, found = outside_fences(text.splitlines())
    check_chapters(label, prose, found, problems)

    section = ""
    item_owner: dict[str, str] = {}
    item = ""
    subsection = ""
    tables: list[tuple[str, str, int, list[tuple[int, str]]]] = []
    action_names: set[str] = set()
    action_bases: list[tuple[int, str]] = []
    item_tables: list[tuple[str, str, int, list[tuple[int, str]]]] = []
    table: list[tuple[int, str]] = []
    scenario_numbers: dict[int, int] = {}
    inv_numbers: dict[int, int] = {}
    formulas: dict[str, list[tuple[int, str]]] = {}
    marks: dict[str, set[str]] = {}

    def close_table() -> None:
        if table:
            tables.append((section, item, table[0][0], list(table)))
            if section in ("状態不変条件", "導出") and item:
                item_tables.append((section, item, table[0][0], list(table)))
            table.clear()

    for number, line in prose:
        if line.lstrip().startswith("|"):
            table.append((number, line))
            continue
        close_table()
        match = HEADING.match(line)
        if not match:
            if section == "前提" and subsection == "前提":
                document.premise_lines.append(line)
            stripped = line.strip()
            if section == TABLE_SECTION and stripped.startswith(DECLARE):
                document.declarations.append(stripped[len(DECLARE):].strip())
            if section == TABLE_SECTION and stripped.startswith(RULE_BASIS):
                if item:
                    action_bases.append((number, stripped[len(RULE_BASIS):].strip()))
                else:
                    problems.append(Problem(f"{label}.line[{number}]", "どの決まりによるかが行いの見出しの下に無い", "参照する決まりは、行為と反応の章の、その行いの `##` の下に置く"))
            if section == "業務シナリオ" and stripped.startswith(("列挙：", FORMULA)):
                problems.append(Problem(f"{label}.line[{number}]", "業務シナリオに値の定義がある",
                                        "定義は業務上の概念か導出など、該当する章に置く"))
            if section == "導出" and item:
                for mark in (FORMULA, "単位：", "丸め："):
                    if stripped.startswith(mark):
                        marks.setdefault(item, set()).add(mark)
                if stripped.startswith(FORMULA):
                    formulas.setdefault(item, []).append((number, stripped[len(FORMULA):].strip()))
            enum = ENUM.match(stripped)
            if enum and stripped.startswith("列挙："):
                where = f"{label}.line[{number}]"
                values = [value.strip() for value in enum.group(2).split("|")]
                if section == "業務シナリオ":
                    continue
                if not ((section == "導出" and item) or (section == STATE_SECTION and subsection == "状態")):
                    problems.append(Problem(where, "列挙が導出の項目の中にも「業務上の事実」の「状態」にも無い", "列挙は、それを使う導出の項目の中か、「業務上の事実」の「状態」に置く"))
                elif enum.group(1) in document.enums:
                    problems.append(Problem(where, f"同じ名前の列挙が二つある: {enum.group(1)}", "列挙の名前を資料の中で一意にする"))
                elif any(not value for value in values) or len(set(values)) != len(values):
                    problems.append(Problem(where, "列挙の値に空か重なりがある", "「列挙：<名前> = <値> | <値> | …」の値を空でなく、互いに異なるものにする"))
                else:
                    document.enums[enum.group(1)] = values
            if section == "状態不変条件" and item and stripped.startswith(PREREQ):
                document.prereqs.setdefault(item, []).append((number, split_names(stripped[len(PREREQ):])))
            continue
        level, title = len(match.group(1)), match.group(2)
        if level == 1:
            chapter = heading_name(title)
            section = SECTION_KINDS.get(chapter, chapter)
            subsection = ""
            item = ""
            continue
        if level == 2:
            subsection = heading_name(title)
        named_item = level == 2 and section not in ("前提", STATE_SECTION)
        named_fact = level == 3 and (section, subsection) in {
            ("前提", "前提"), (STATE_SECTION, "状態")
        }
        if SCENARIO_HEADING_START.match(title) and (section != "業務シナリオ" or level != 2):
            problems.append(Problem(f"{label}.line[{number}]", "業務シナリオの章の外にあるか、見出しの階層が違う", "業務シナリオの章の `##` にだけ番号を付ける"))
        if INV_ANY.match(title) and (section != "状態不変条件" or level != 2):
            problems.append(Problem(f"{label}.line[{number}]", "状態不変条件の章の外にあるか、見出しの階層が違う", "状態不変条件の章の `##` にだけ番号を付ける"))
        if not (named_item or named_fact):
            continue
        if section == "業務シナリオ":
            scenario = SCENARIO_HEADING.match(title)
            if not scenario:
                problems.append(Problem(f"{label}.line[{number}]", "業務シナリオの見出しが「## 業務シナリオ<番号>　<業務結果>」の形ではない", "番号と業務結果の間に全角空白を置く"))
            elif (value := int(scenario.group(1))) == 0:
                problems.append(Problem(f"{label}.line[{number}]", "業務シナリオの番号が 0 である", "番号は 1 以上にする"))
            elif value in scenario_numbers:
                problems.append(Problem(f"{label}.業務シナリオ{scenario.group(1)}", f"業務シナリオの番号が {scenario_numbers[value]} 行目と重複している", "業務シナリオの番号を資料の中で一意にする"))
            else:
                scenario_numbers[value] = number
        if section == "状態不変条件":
            inv = INV.match(title)
            if not inv:
                problems.append(Problem(f"{label}.line[{number}]", "状態不変条件の見出しが「## 状態不変条件<番号>　<名前>」の形ではない", "状態不変条件ごとに、資料の中で一意な状態不変条件の番号を付ける。発行した番号は振り直さない"))
            else:
                value = int(inv.group(1))
                if value == 0:
                    problems.append(Problem(f"{label}.状態不変条件{inv.group(1)}", "状態不変条件の番号が 0 である", "状態不変条件の番号は 1 以上にする"))
                elif value in inv_numbers:
                    problems.append(Problem(f"{label}.状態不変条件{inv.group(1)}", f"状態不変条件の番号が {inv_numbers[value]} 行目と重複している", "状態不変条件の番号を資料の中で一意にする。桁が違っても同じ数は同じ番号である"))
                else:
                    inv_numbers[value] = number
                title = inv.group(2).strip()
        if section == TABLE_SECTION:
            if title in action_names:
                problems.append(Problem(f"{label}.line[{number}]", f"同じ名前の行いが二つある: {title}", "一つの行いの条件と結果は、同じ見出しの下にまとめる"))
            action_names.add(title)
            item = title
        if section in ITEM_SECTIONS:
            name = ENGLISH_SUFFIX.sub("", title).strip() if section == STATE_SECTION else title
            if "、" in name:
                problems.append(Problem(f"{label}.{section}.{name}", "項目の名前が「、」を含む", "「、」は表の欄の区切りに使うので、名前に含めない"))
            if name in item_owner:
                problems.append(Problem(f"{label}.{section}.{name}", f"同じ名前が{item_owner[name]}の節にもある", "前提、状態不変条件、状態、導出の項目の名前を、四つの節を通して一意にする"))
            else:
                item_owner[name] = section
                document.items[section][name] = number
            item = name
        if section == "前提":
            document.premise_lines.append(line)
    close_table()

    check_items(label, document, item_tables, formulas, marks, problems)
    check_table(label, document, tables, problems)
    bases = set().union(*document.items.values())
    for number, reference in action_bases:
        names = [name.strip() for name in reference.split("、")]
        for name in names:
            if not name:
                problems.append(Problem(f"{label}.line[{number}]", "どの決まりによるかに空の名前がある", "参照する決まりの名前を「、」で区切って書く"))
            elif name not in bases:
                problems.append(Problem(f"{label}.line[{number}]", f"行いが参照する決まりが前提、状態不変条件、状態、導出のどれにも無い: {name}", "前提、状態不変条件、状態、導出の項目の名前をそのまま書く"))

    rejecting = set(document.items["状態不変条件"]) | set(document.items["前提"]) | set(document.items[STATE_SECTION])
    rejecting.update(action_names)
    for _, language, body in found:
        if language != "gherkin":
            continue
        if sum(1 for line in body if line.lstrip().startswith("When:")) > 1:
            problems.append(Problem(f"{label}.業務シナリオ.When", "一つの業務シナリオに When が二つ以上ある", "When と Then を一組にし、前の場面の結果は Given に置いて、場面ごとに業務シナリオを分ける"))
        for line in body:
            rule = RULE.match(line)
            if rule and rule.group(1) not in rejecting:
                problems.append(Problem(f"{label}.Rule.{rule.group(1)}", "NOTE: Rule の名前が、状態不変条件、前提、状態、行為のいずれにも無い", "拒否の業務シナリオの Rule には、その行いを拒む根拠となる状態不変条件、前提、状態、行為の名前をそのまま書く"))
    return document


def coverage(columns: list[str], rows: list[tuple[int, dict[str, str]]], domains: dict[str, set[str]] | None = None) -> tuple[list[dict[str, str]], list[tuple[dict[str, str], list[int]]]]:
    """取りうる値の組み合わせのうち、当てはまる行が無いものと、二つ以上あるもの（と行番号）を返す。
    domains が無ければ、列ごとに行に現れた「どれでも」以外の値を取りうる値とする。"""
    if domains is None:
        domains = {column: {row[column] for _, row in rows if row.get(column, ANY) != ANY} for column in columns}
    combos: list[dict[str, str]] = [{}]
    for column in columns:
        if domains[column]:
            combos = [dict(combo, **{column: value}) for combo in combos for value in sorted(domains[column])]
    missing: list[dict[str, str]] = []
    overlapping: list[tuple[dict[str, str], list[int]]] = []
    for combo in combos:
        hits = [number for number, row in rows if all(row.get(column, ANY) in (ANY, value) for column, value in combo.items())]
        if not hits:
            missing.append(combo)
        elif len(hits) > 1:
            overlapping.append((combo, hits))
    return missing, overlapping


def show(combo: dict[str, str]) -> str:
    return "、".join(f"{column}={value}" for column, value in combo.items()) or "（条件なし）"


def check_items(label: str, document: Document, item_tables, formulas, marks, problems: list[Problem]) -> None:
    rejecting = set(document.items["状態不変条件"]) | set(document.items["前提"])
    seen: set[str] = set()
    for section, item, start, rows in item_tables:
        header = cells(rows[0][1])
        if header[-1] != ANSWER:
            continue
        where = f"{label}.{section}.{item}"
        if section == "導出" and item in seen:
            problems.append(Problem(where, "導出の一項目に決定表が二つある", "一つの導出の場合分けは一つの決定表にまとめる"))
            continue
        seen.add(item)
        body = rows[1:]
        if body and SEPARATOR.match(body[0][1].strip()):
            body = body[1:]
        columns = header[:-1]
        parsed: list[tuple[int, dict[str, str]]] = []
        answers: set[str] = set()
        answer_enum = document.enums.get(item) if section == "導出" else None
        for number, line in body:
            row = cells(line)
            if len(row) != len(header):
                problems.append(Problem(f"{label}.line[{number}]", "列数が決定表の見出しと一致しない", "各行を見出しと同じ列数にする"))
                continue
            if any(not cell for cell in row):
                problems.append(Problem(f"{label}.line[{number}]", "決定表に空の欄がある", f"どの値でもよい条件は「{ANY}」と書く"))
                continue
            for column, value in zip(columns, row[:-1]):
                if column in document.enums and value != ANY and value not in document.enums[column]:
                    problems.append(Problem(f"{label}.line[{number}]", f"列挙「{column}」に無い値: {value}", f"列の名前が列挙の名前なら、値は列挙の値か「{ANY}」にする"))
            never = NEVER.match(row[-1])
            if answer_enum is not None and not never and row[-1] not in answer_enum:
                problems.append(Problem(f"{label}.line[{number}]", f"列挙「{item}」に無い答え: {row[-1]}", "列挙を持つ導出の答えは、列挙の値か「起こらない（<名前>）」にする"))
            if never:
                for name in split_names(never.group(1)):
                    if name not in rejecting:
                        problems.append(Problem(f"{label}.line[{number}]", f"起こらないの名前が状態不変条件にも前提にも無い: {name}", "起こらない組み合わせは、それを起こさない状態不変条件か前提の名前で「起こらない（<名前>）」と書く"))
            else:
                answers.add(row[-1])
            parsed.append((number, dict(zip(columns, row[:-1]))))
        domains = {column: set(document.enums[column]) if column in document.enums else {row[column] for _, row in parsed if row.get(column, ANY) != ANY} for column in columns}
        missing, overlapping = coverage(columns, parsed, domains)
        for combo in missing:
            problems.append(Problem(where, f"決定表に当てはまる行が無い組み合わせ: {show(combo)}", f"その組み合わせの行を足す。起こりえないなら答えを「起こらない（<状態不変条件の名前>）」にした行を置く"))
        for combo, hits in overlapping:
            problems.append(Problem(where, f"決定表で二つ以上の行が当てはまる組み合わせ: {show(combo)}（{'、'.join(map(str, hits))}行目）", f"「{ANY}」を値に分け、どの組み合わせにも行がちょうど一つ当てはまるようにする"))
        if section == "導出":
            document.answers[item] = set(answer_enum) if answer_enum is not None else answers
    for item, lines in formulas.items():
        for number, formula in lines:
            left = formula.split("=", 1)[0].strip() if "=" in formula else None
            if left != item:
                problems.append(Problem(f"{label}.line[{number}]", "式が「<導出の名前> = <式>」の形ではない", "式の左辺を、その導出の見出しの名前にする"))
        for mark in ("単位：", "丸め："):
            if mark not in marks.get(item, set()):
                problems.append(Problem(f"{label}.導出.{item}", f"式を持つ導出に「{mark}」の行が無い", "式には、単位と丸めを一行ずつ添える。丸めないなら「丸め：丸めない」と書く"))
    graph: dict[str, list[str]] = {}
    for item, lines in document.prereqs.items():
        for number, names in lines:
            for name in names:
                if name not in rejecting:
                    problems.append(Problem(f"{label}.line[{number}]", f"判定の前提の名前が状態不変条件にも前提にも無い: {name}", "判定の前提には、満たされないとこの制約を判定できない状態不変条件か前提の名前を書く"))
                elif name in document.items["状態不変条件"]:
                    graph.setdefault(item, []).append(name)
    for start in graph:
        stack, visited = list(graph[start]), set()
        while stack:
            node = stack.pop()
            if node == start:
                problems.append(Problem(f"{label}.状態不変条件.{start}", "判定の前提をたどると同じ状態不変条件へ戻る", "判定の前提は、先に判定する状態不変条件へだけ向ける"))
                break
            if node not in visited:
                visited.add(node)
                stack.extend(graph.get(node, []))


def check_table(label: str, document: Document, tables: list[tuple[str, str, int, list[tuple[int, str]]]], problems: list[Problem]) -> None:
    states = set(document.items[STATE_SECTION])
    bases = set().union(*(document.items[section] for section in ITEM_SECTIONS))
    rejecting = set(document.items["前提"]) | set(document.items["状態不変条件"]) | states
    decision_tables = 0
    groups: dict[tuple[str, str, str], list[tuple[int, str]]] = {}
    actions: dict[tuple[str, str], int] = {}
    multi_reason = 0
    for section, item, start, rows in tables:
        is_decision = cells(rows[0][1]) == TABLE_HEADERS
        if section == "業務シナリオ" and cells(rows[0][1])[-1] == ANSWER:
            problems.append(Problem(f"{label}.line[{start}]", "業務シナリオに値の定義がある",
                                    "決定表は対象の状態不変条件か導出の項目に置く"))
        if not is_decision:
            if section == TABLE_SECTION and not item:
                problems.append(Problem(f"{label}.line[{start}]", f"行いの見出しの外に、見出し行が『| {' | '.join(TABLE_HEADERS)} |』ではない表がある", "条件を比べる表は、行為と反応の章の、その行いの `##` の下に置く"))
            continue
        decision_tables += 1
        if section != TABLE_SECTION:
            problems.append(Problem(f"{label}.line[{start}]", f"判断の表が{TABLE_SECTION}の節の外にある", f"判断の表は「# {TABLE_SECTION}」の下に置く"))
        if decision_tables > 1:
            problems.append(Problem(f"{label}.line[{start}]", "判断の表が二つ目である", "状態と行いの組み合わせは、一つの表に一行ずつ置く"))
        body = rows[1:]
        if body and SEPARATOR.match(body[0][1].strip()):
            body = body[1:]
        for number, line in body:
            row = cells(line)
            where = f"{label}.line[{number}]"
            if len(row) != len(TABLE_HEADERS):
                problems.append(Problem(where, "列数が判断の表の見出しと一致しない", "各行を、いつ、誰が、何をすると、何が起きる、どの決まりによるかの五列にする"))
                continue
            state, who, doing, happens, basis = row
            refused = happens.startswith(REFUSED)
            action = ACTION.match(doing)
            verb, branch = (action.group(1).strip(), action.group(2).strip()) if action else (doing, "")
            actions.setdefault((who, verb), number)
            for name in (split_names(state) or [state]):
                groups.setdefault((name, who, verb), []).append((number, branch))
            if refused and basis != NO_RULE and sum(name in (set(document.items["前提"]) | set(document.items["状態不変条件"])) for name in split_names(basis)) >= 2:
                multi_reason = number
            if state == ALWAYS:
                if states:
                    problems.append(Problem(where, f"状態を持つ資料のいつの欄が「{ALWAYS}」である", "いつの欄には状態の名前を書く。対象がまだ無い場合も、該当する状態の名前を書く"))
            else:
                for name in split_names(state) or [state]:
                    if name not in states:
                        problems.append(Problem(where, f"いつの欄の名前が「業務上の事実」の「状態」に無い: {name}", f"「業務上の事実」の「状態」の名前を「、」で区切って書くか、状態を持たない業務では「{ALWAYS}」にする"))
            if basis == NO_RULE:
                if refused:
                    problems.append(Problem(where, f"できない行のどの決まりによるかが「{NO_RULE}」である", "できない行には、拒む決まりになる状態不変条件、前提、状態の名前を一つ以上置く"))
                continue
            names = split_names(basis)
            for name in names:
                if name not in bases:
                    problems.append(Problem(where, f"どの決まりによるかの名前が前提、状態不変条件、状態、導出のどれにも無い: {name}", f"前提、状態不変条件、状態、導出の項目の名前を「、」で区切って書く。できない行でなく頼る決まりが無ければ「{NO_RULE}」にする"))
            if refused and not any(name in rejecting for name in names):
                problems.append(Problem(where, "できない行のどの決まりによるかに、状態不変条件、前提、状態の名前が無い", "できない行には、拒む決まりになる状態不変条件、前提、状態の名前を一つ以上置く"))
    check_cover(label, document, groups, actions, problems)
    if multi_reason and not any(value in DECLARE_VALUES for value in document.declarations):
        problems.append(Problem(f"{label}.line[{multi_reason}]", "状態不変条件と前提を二つ以上置くできない行があるのに、拒む理由の示し方が無い", f"表の前に「{DECLARE}当たったすべて」か「{DECLARE}欄の順で最初の一つ」の行を置く"))


def check_cover(label: str, document: Document, groups, actions, problems: list[Problem]) -> None:
    states = list(document.items[STATE_SECTION]) or [ALWAYS]
    for (who, verb), number in actions.items():
        for state in states:
            if (state, who, verb) not in groups:
                problems.append(Problem(f"{label}.line[{number}]", f"判断の表に無い組み合わせ: {state} × {who}が{verb}", "その状態でその行いをしたときの行を足す。受けないなら、できない行にして状態の名前を根拠に置く"))
    calcs = sorted(document.answers, key=len, reverse=True)
    for (state, who, verb), rows in groups.items():
        if len(rows) == 1 and not rows[0][1]:
            continue
        where = f"{label}.line[{rows[0][0]}]"
        parsed: list[tuple[int, dict[str, str]]] = []
        columns: list[str] = []
        for number, branch in rows:
            if not branch:
                problems.append(Problem(f"{label}.line[{number}]", f"{state} × {who}が{verb}の行が二つ以上あるのに、分かれ目が無い", "何をするとを「<行い>（<導出の名前>が<答え>）」にして、行を分けるものを書く"))
                parsed = []
                break
            conditions: dict[str, str] = {}
            for condition in split_names(branch):
                calc = next((name for name in calcs if condition.startswith(name + "が")), None)
                if calc is None or condition[len(calc) + 1:] not in document.answers[calc]:
                    problems.append(Problem(f"{label}.line[{number}]", f"分かれ目が、決定表を持つ導出の答えの形ではない: {condition}", "分かれ目は「<導出の名前>が<答え>」にし、その導出の決定表に答えを置く"))
                    parsed = []
                    break
                conditions[calc] = condition[len(calc) + 1:]
                if calc not in columns:
                    columns.append(calc)
            else:
                parsed.append((number, conditions))
                continue
            break
        if not parsed:
            continue
        domains = {calc: document.answers[calc] for calc in columns}
        # 取りうる値は、分かれ目に現れた値ではなく、導出の決定表の答えのすべてにする
        missing, overlapping = coverage(columns, parsed, domains)
        for combo in missing:
            problems.append(Problem(where, f"{state} × {who}が{verb}で、当てはまる行が無い分かれ目: {show(combo)}", "その答えの行を足す"))
        for combo, hits in overlapping:
            problems.append(Problem(where, f"{state} × {who}が{verb}で、二つ以上の行が当てはまる分かれ目: {show(combo)}（{'、'.join(map(str, hits))}行目）", "分かれ目を分け、どの答えの組にも行がちょうど一つ当てはまるようにする"))



def premise_links(document: Document) -> list[Path]:
    targets: list[Path] = []
    for line in document.premise_lines:
        for target in LINK.findall(line):
            if "://" in target or target.startswith(("#", "mailto:")):
                continue
            targets.append((document.path.parent / target.split("#", 1)[0]).resolve())
    return targets


def read_all(paths: list[Path]) -> dict[Path, str] | None:
    texts: dict[Path, str] = {}
    for path in paths:
        try:
            texts[path] = path.read_text(encoding="utf-8")
        except OSError as error:
            print(json.dumps({"error": f"読めない: {path}: {error}"}, ensure_ascii=False))
            return None
    return texts


def main() -> int:
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command not in {"check", "check-set"} or len(sys.argv) < 3 or (command == "check" and len(sys.argv) != 3):
        print(json.dumps({"error": "usage: business_knowledge.py check <保存した資料のパス> | check-set <照合する業務知識のパス>..."}, ensure_ascii=False))
        return 2
    paths = [Path(arg).resolve() for arg in sys.argv[2:]]
    texts = read_all(paths)
    if texts is None:
        return 2
    problems: list[Problem] = []
    documents = [check_document(path, texts[path], problems) for path in paths]
    unverified: list[dict] = []
    if command == "check-set":
        for index, document in enumerate(documents):
            defined = {name: section for section in ("状態不変条件", STATE_SECTION, "導出") for name in document.items[section]}
            for earlier in documents[:index]:
                for section in ("状態不変条件", STATE_SECTION, "導出"):
                    for name in earlier.items[section]:
                        if name in defined:
                            problems.append(Problem(f"{document.path}.{defined[name]}.{name}", f"同じ名前を{earlier.path}も{section}として定義している", "決まりと名前は持ち主の資料一か所だけで定義し、ほかの資料は前提として名前と持ち主へのリンクで指す"))
            for target in premise_links(document):
                if not target.exists():
                    unverified.append({"unverified": str(target), "detail": f"{document.path} の前提が指す資料がまだ無い"})
    for problem in problems:
        print(problem.emit())
    for item in unverified:
        print(json.dumps(item, ensure_ascii=False))
    status = "ng" if problems else "ok"
    if command == "check":
        print(json.dumps({"status": status, "subject": str(paths[0]), "problems": len(problems)}, ensure_ascii=False))
    else:
        print(json.dumps({"status": status, "documents": len(paths), "problems": len(problems), "unverified": len(unverified)}, ensure_ascii=False))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
