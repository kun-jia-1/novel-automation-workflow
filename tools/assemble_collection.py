#!/usr/bin/env python3
"""Assemble chapter files into final book MD + PDF-input MD.
Extracts prompt blocks -> Chapter 11 Prompt Pack; checklist sections -> Appendix A;
moves Appendix B (templates, in 00-front) to the end.
"""
import re, os, sys

BASE = os.path.expanduser('~/workspace/whop/short-story-workflow')
FILES = ['00-front.md', '01-scout-outliner.md', '02-writer-core.md',
         '03-writer-styles.md', '04-polisher.md', '05-title-standards.md']

CFG = {
 'en': dict(
   out_md='product/The-Short-Story-Pipeline-EN.md',
   pdf_md='work/en-book-pdf.md',
   appendix_b='# Appendix B',
   prompt_re=re.compile(r'^## (Agent \d Prompt — Paste-Ready|Shared Rules Prompt — Paste-Ready)\s*$'),
   checklist_word='Checklist',
   ch11='# Chapter 11: The Prompt Pack\n\nAll six prompts in one place. Prepend the Shared Rules Prompt to any agent prompt, or run each agent prompt on its own. Each prompt is identical to the one at the end of its chapter.\n',
   app_a='# Appendix A: Master Checklists\n\nEvery checklist in the book, collected for quick reference during a run. Each is identical to the checklist in its home chapter.\n',
   contents='## Contents\n',
 ),
 'cn': dict(
   out_md='product/短篇小说流水线系统-CN.md',
   pdf_md='work/cn-book-pdf.md',
   appendix_b='# 附录B',
   prompt_re=re.compile(r'^## (提示词（可直接粘贴）|共享规则提示词（可直接粘贴）)\s*$'),
   checklist_word='清单',
   ch11='# 第十一章 提示词包\n\n六份提示词集中于此。共享规则提示词可前置到任一虾的提示词之前，也可单独使用。每份提示词与各章末尾的版本完全一致。\n',
   app_a='# 附录A 清单总汇\n\n全书所有清单集中于此，运行中快速查阅。每份清单与所在章节的版本完全一致。\n',
   contents='## 目录\n',
 ),
}

def split_sections(md):
    """Yield (level, heading, body_lines) for headings outside fenced code.
    Preamble before first heading yielded as (0, '', lines)."""
    lines = md.split('\n')
    sections = []
    cur_level, cur_head, cur = 0, '', []
    in_fence = False
    for line in lines:
        if line.strip().startswith('```'):
            in_fence = not in_fence
            cur.append(line); continue
        m = None if in_fence else re.match(r'^(#{1,4})\s+(.*)$', line)
        if m:
            sections.append((cur_level, cur_head, cur))
            cur_level, cur_head, cur = len(m.group(1)), m.group(2).strip(), []
        else:
            cur.append(line)
    sections.append((cur_level, cur_head, cur))
    return sections

def assemble(lang):
    cfg = CFG[lang]
    parts = []
    appendix_b = ''
    for fn in FILES:
        text = open(os.path.join(BASE, 'work', lang, fn), encoding='utf-8').read()
        if fn == '00-front.md':
            idx = text.find('\n' + cfg['appendix_b'])
            if idx != -1:
                appendix_b = text[idx+1:].strip() + '\n'
                text = text[:idx].rstrip() + '\n'
        parts.append(text.strip())
    body = '\n\n'.join(parts) + '\n'

    sections = split_sections(body)
    prompts, checklists = [], []
    cur_chapter = ''
    for level, head, lines in sections:
        if level == 1:
            cur_chapter = head
        if level == 2 and cfg['prompt_re'].match('## ' + head):
            label = head
            if lang == 'cn' and head == '提示词（可直接粘贴）':
                # label by chapter: 第三章 情报虾... -> 情报虾提示词
                m = re.search(r'第.章\s*([^：:]+)', cur_chapter)
                label = (m.group(1).strip() + '提示词') if m else head
            prompts.append((label, '\n'.join(lines).strip()))
        if level in (2, 3) and cfg['checklist_word'] in head and 'Paste-Ready' not in head and '可直接粘贴' not in head:
            checklists.append((cur_chapter, level, head, '\n'.join(lines).strip()))

    ch11 = cfg['ch11']
    for label, text in prompts:
        ch11 += f'\n## {label}\n\n{text}\n'
    app_a = cfg['app_a']
    for chapter, level, head, text in checklists:
        app_a += f'\n## {head}（{chapter}）\n\n{text}\n' if lang == 'cn' else \
                 f'\n## {head} ({chapter})\n\n{text}\n'

    full = body.rstrip() + '\n\n' + ch11.rstrip() + '\n\n' + app_a.rstrip() + '\n\n' + appendix_b

    # contents list from # headings (outside fences)
    toc = []
    for level, head, _ in split_sections(full):
        if level == 1:
            toc.append(f'- {head}')
    # insert contents after author line (first occurrence of StarlightSaga line)
    lines = full.split('\n')
    for i, line in enumerate(lines[:15]):
        if 'StarlightSaga' in line:
            lines[i+1:i+1] = ['', cfg['contents'].strip(), ''] + toc
            break
    full = '\n'.join(lines)

    out = os.path.join(BASE, cfg['out_md'])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(full)

    # PDF input: drop title block + contents, promote How-to-Use to chapter
    pdf = full
    m = re.search(r'^## (How to Use This Book|使用说明)\s*$', pdf, re.M)
    if m:
        pdf = '# ' + m.group(1) + '\n' + pdf[m.end():]
    open(os.path.join(BASE, cfg['pdf_md']), 'w', encoding='utf-8').write(pdf)
    print(lang, 'prompts:', len(prompts), [p[0] for p in prompts])
    print(lang, 'checklists:', len(checklists))
    print(lang, 'chars:', len(full), '->', out)

if __name__ == '__main__':
    for lang in (sys.argv[1:] or ['en', 'cn']):
        assemble(lang)
