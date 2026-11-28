# rfi-register-agent

由一堆工程電郵做出 **RFI 登記冊**：AI 整理，固定規則核對圖則及計期限，AI 起草回覆，**兩步人手放行**；全程不發送、不連郵箱。
From a pile of project emails to an RFI register: the model reads, fixed rules check and calculate, the model drafts, two people release. Nothing is sent.

> All data used with this repository is fictitious. 本 repo 所用資料均屬虛構。

> **The demonstration data (cases, expected outputs, answer keys) is not in this Git repository; it is shared separately on Drive.**
> **示範資料（案例、預期結果、答案表）不在本 Git repo，另行在 Drive 分享。**

## Skill layers 技能層級
| Layer 層 | File | English | 繁體中文 |
|---|---|---|---|
| 1 | [`PROJECT.md`](PROJECT.md) | Work context | 工作背景 |
| 2 | [`AGENT.md`](AGENT.md) | Role and authority | 角色與權限 |
| 3 | [`SKILL.md`](SKILL.md) | Procedure, each step tagged `[DET]` `[LLM]` `[HUM]` `[CFG]` | 程序，每步標示控制類型 |

A portable copy for teaching 可直接複製的教學版: [`teaching_package/agent-skill/rfi-register/`](teaching_package/agent-skill/rfi-register/)

## Teaching package 教學包
Start at 由此開始: [`teaching_package/00_READ_ME.md`](teaching_package/00_READ_ME.md). Three cases 三個個案 (from Drive): `case1` normal week, `case2` awkward queries, `case3` suspicious mail and release gate. Copy `case1/`, `case2/`, `case3/` and `instructor/` into `teaching_package/`.

## Verify 驗證
```bash
python tools/verify.py
```
Python 3.10+, standard library only; no network. 只用標準函式庫，毋須連網。

| Result 結果 | Meaning 意思 |
|---|---|
| `PASS` (exit 0) | Everything checked, including all three cases 全部核對通過 |
| `INCOMPLETE` (exit 2) | Code checks passed, **no case checked** (data not copied in) 程式通過，但沒有核對任何案例 |
| `FAIL` (exit 1) | Something failed 有項目不通過 |

## Structure 結構
```
rfi-register-agent/
├── PROJECT.md  AGENT.md  SKILL.md  AGENTS.md
├── workflows/rfi_register.md     human procedure 人手程序
├── config/office_rules.json      [CFG] owners and follow-up rules
├── tools/                        [DET] rules, checker, release gate, build, verify
├── tests/                        planted errors must be caught
├── teaching_package/             read-me and portable skill (cases and keys come from Drive, git-ignored)
├── input/  outputs/              your own runs (git-ignored)
```

## Limits 限制
- Expected outputs were drafted with AI assistance and have not been reviewed by a person or a contract professional. 預期結果由 AI 協助撰寫，未經人手或合約專業覆核。
- No AI tool has been run end to end on these three cases. Grok Bot has not been tried. 三個個案未經任何 AI 工具全程試跑；Grok Bot 未試。
- Office rules are teaching assumptions. 辦公室規則屬教學假設。
