"""Offline figures, side-by-side line notes and source-linked experiment results."""
import base64
from html import escape

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer


def text(value):
    return escape(str(value))


def rich(value):
    return ''.join('<code>' + text(part) + '</code>' if i % 2 else text(part)
                   for i, part in enumerate(value.split('`')))


def raw_link(name, code):
    payload = base64.b64encode(code.encode('utf-8')).decode('ascii')
    return f'<a class="script-download" download="{name}" href="data:text/plain;charset=utf-8;base64,{payload}">下载 {name}</a>'


def reader(code, first, uid, notes, key):
    # Highlight the complete excerpt so multiline strings keep their colours.
    raw = code.rstrip('\n').split('\n')
    formatted = highlight('\n'.join(raw), PythonLexer(stripnl=False, ensurenl=False),
                          HtmlFormatter(nowrap=True)).rstrip('\n').split('\n')
    if len(formatted) != len(raw):
        raise ValueError(f'语法高亮改变了行数 {uid}')
    rows = []
    for number, (line, markup) in enumerate(zip(raw, formatted), first):
        if not line.strip():
            rows.append('<div class="read-row blank" aria-hidden="true"><code class="code-text"></code></div>')
            continue
        label = f'{uid}-L{number}'
        note = notes[f'{key}:{number}']
        rows.append(f'<div class="read-row" id="{label}" data-line="{number}">'
                    f'<button type="button" class="ln-select" aria-label="选中第 {number} 行" aria-describedby="{label}-note">{number}</button>'
                    f'<code class="code-text">{markup}</code>'
                    f'<div class="line-note" id="{label}-note">{rich(note)}</div></div>')
    return (f'<div class="reading" id="{uid}"><div class="reading-tools">'
            '<b>对着代码读</b><div class="reader-controls">'
            '<button type="button" data-read="previous" aria-label="选中上一行">↑ 上一行</button>'
            '<button type="button" data-read="next" aria-label="选中下一行">↓ 下一行</button>'
            '<button type="button" data-read="notes" aria-pressed="true">隐藏行注</button>'
            '<button type="button" class="copy">复制代码</button></div></div>'
            '<div class="reading-lines src">'+''.join(rows)+'</div></div>')


# Where the exercise performs the operation pictured in each chapter.
FIGURE_LINES = {
    1:(97,'选出下一个编号'), 2:(5,'把文字换成编号'), 3:(5,'把补齐位置标为跳过'),
    4:(5,'对每个位置单独归一化'), 5:(6,'挡住未来再分配权重'), 6:(4,'把每个 KV 头配给两个查询头'),
    7:(10,'旋转后再求点积'), 8:(10,'把两条支路相乘再加回输入'), 9:(5,'让前向权重为 1 又能求梯度'),
    10:(15,'把缓存和新词一起送回模型'), 11:(6,'跳过没有标签的位置'), 12:(9,'累积这个微批的梯度'),
    13:(10,'找到真正需要评分的相邻词'), 14:(9,'把支路合并进权重'), 15:(8,'计算两份概率分布的差异'),
    16:(5,'比较策略和参考的偏好差距'), 17:(9,'选出回答对应的分数'), 18:(7,'把后一时刻的优势往前传'),
    19:(9,'观察 CISPO 怎样截断权重'), 20:(7,'实际调用函数'), 21:(7,'只给选中的位置算损失'),
    22:(4,'按有效词数求平均'), 23:(7,'改变权重精度再计算输出'), 24:(18,'测量权重更新了多少'),
}


def scenario(number, item):
    uid = f't{number:02}-figure'
    line, action = FIGURE_LINES[number]
    cases = item['cases']
    if len(cases) < 3 or len({case['label'] for case in cases}) != len(cases):
        raise ValueError(f'互动操作太少或重复 {uid}')
    options, boards = [], []
    first = cases[0]['rows']
    for i, case in enumerate(cases):
        rows = case['rows']
        width = len(rows[0])
        if width < 2 or not all(len(row) == width for row in rows):
            raise ValueError(f'互动图单元格不齐 {uid} {i}')
        options.append(f'<button type="button" data-case="{i}" aria-controls="{uid}-board-{i}" aria-pressed="{str(i == 0).lower()}">{rich(case["label"])}</button>')
        grid = []
        for j, row in enumerate(rows):
            base_row = next((r for r in first if r[0] == row[0]), None)
            cells = []
            for k, val in enumerate(row[1:], 1):
                changed = bool(i and base_row is not None and (len(base_row) <= k or base_row[k] != val))
                cells.append('<td><span class="figure-cell' + (' changed' if changed else '') + '">'
                             + ('<span class="sr-only">与第一组不同，</span>' if changed else '') + rich(str(val)) + '</span></td>')
            grid.append('<tr><th scope="row">' + rich(str(row[0])) + '</th>' + ''.join(cells) + '</tr>')
        boards.append(f'<div data-board="{i}" id="{uid}-board-{i}"' + (' hidden' if i else '') +
                      '><div class="figure-scroll" tabindex="0" role="region" aria-label="按行对齐的互动图"><table class="figure-grid"><tbody>' +
                      ''.join(grid) + '</tbody></table></div><p class="figure-result">' + rich(case['result']) + '</p></div>')
    return (f'<section class="figure-card" id="{uid}"><div class="figure-heading"><span class="figure-mark" aria-hidden="true">▦</span>'
            f'<h3>{rich(item["title"])}</h3></div><p>{rich(item["prompt"])}</p>'
            '<div class="case-controls" role="group" aria-label="选择图中的条件">' + ''.join(options) +
            '</div><div aria-live="polite" aria-atomic="true">' + ''.join(boards) + '</div>'
            f'<p class="figure-link"><a href="#c{number:02}-lab-original-L{line}">去代码里看「{text(action)}」 · L{line} →</a></p></section>')


def chapter_links(num):
    first = f'<a href="#t{num}-figure">看互动图</a>'
    return ('<nav class="chapter-links" aria-label="本章动手入口">' + first +
            f'<a href="#c{num}-read">逐行读源码</a><a href="#c{num}-lab">运行和对照实验</a></nav>')


def lab_view(n, lab, altered, changes, record, learning, env, baseline_read):
    num = f'{n:02}'
    title, original = lab
    change_title, modified = altered
    lab_id = f'c{num}-lab'
    html = [f'<section class="lab-panel" id="{lab_id}"><h3>动手实验 · {text(title)}</h3>',
            '<p class="lab-task">' + rich(learning['task']) + '</p>',
            f'<p class="desc">{text(env)}。解压<a href="#run">实验包</a>，在有 <code>lab_{num}.py</code> 的目录打开终端。两个版本的命令、脚本和输出都在下面。</p>',
            '<div class="run-choices" role="group" aria-label="选择要比较的 Python 脚本">'
            '<button type="button" data-mode="original" aria-pressed="true">原版</button>'
            '<button type="button" data-mode="changed" aria-pressed="false">改动版 · ' + text(change_title) + '</button></div>']
    for mode, code in [('original', original), ('changed', modified)]:
        changed = mode == 'changed'
        filename = f'lab_{num}' + ('_changed' if changed else '') + '.py'
        section_id = f'{lab_id}-{mode}'
        html.append(f'<div class="run-view" data-version="{mode}"' + (' hidden' if changed else '') + '>')
        if changed:
            html.append('<h4>具体改了哪一行</h4><div class="edits">')
            for line, old, new, reason in changes:
                html.append(f'<div><b>L{line}</b><p>{rich(reason)}</p><code class="removed"><i>原</i>{text(old.strip())}</code>'
                            f'<code class="added"><i>改</i>{text(new.strip())}</code></div>')
            html.append('</div>')
        html.append(f'<div class="run-command"><code>python {filename}</code>{raw_link(filename, code.rstrip()+chr(10))}</div>'
                    '<h4>这次 Python 实际打印了什么</h4><p class="desc">点输出左侧的行号，可以找到写出它的那行代码。</p>'
                    '<div class="trace-output" aria-label="Python 实测输出">')
        for row in record[mode]:
            line = row['line']
            html.append(f'<div><a class="trace-link" href="#{section_id}-L{line}" aria-label="查找打印这项结果的第 {line} 行">L{line} ↗</a>'
                        f'<samp>{text(row["text"])}</samp></div>')
        html.append('</div><p class="effect"><b>读这个结果</b> ' + rich(learning['effect'] if changed else baseline_read) + '</p>')
        notes = learning['notes'] if not changed else dict(learning['notes'])
        if changed:
            # For unchanged lines, explain against the original when the annotation uses example values.
            overrides = {line: reason for line, _, _, reason in changes}
            notes.update({f'lab:{line}': reason for line, reason in overrides.items()})
            notes.update(learning.get('changed_notes', {}))
        html.append('<details class="lab-reading"><summary>' +
                    ('对照改动版的完整代码与行注' if changed else '展开完整脚本，逐行读注解') +
                    f'（{len(code.rstrip().splitlines())} 行）</summary>')
        html.append(reader(code, 1, section_id, notes, 'lab') + '</details></div>')
    return ''.join(html) + '</section>'
