# PROJECT.md — RFI Register Agent / RFI 登記代理

> Layer 1 of 3 · **The work context: what is being done, with what, by whom.**
> 三層結構之第一層 · **工作背景：處理何事、使用何物、由誰負責。**
> Layer 2 `AGENT.md` = role and authority · Layer 3 `SKILL.md` = procedure.

## 1. Purpose / 目的
| English | 繁體中文 |
|---|---|
| Turn project emails into a draft email log and RFI register, check cited drawings, set owners and follow-up dates, draft replies and stop for a two-step release. | 把工程電郵整理成電郵紀錄及 RFI 登記冊草稿，核對所引圖則，訂定責任人及跟進日期，起草回覆，並停下等兩步放行。 |
| Decision owner: the Contract Manager. The agent prepares; people decide. | 決策人：合約經理。代理負責準備，由人決定。 |

## 2. Files and control / 檔案及控制
| Path 路徑 | Control | English | 繁體中文 |
|---|---|---|---|
| `SKILL.md`, `AGENT.md`, `PROJECT.md` | `[LLM]` bound | Instructions the model follows | 模型須遵循的指令 |
| `workflows/rfi_register.md` | `[HUM]` | The human procedure | 人手程序 |
| `config/office_rules.json` | `[CFG]` | Owners, due-soon window, follow-up days | 責任人、到期窗口、跟進日數 |
| `tools/next_steps.py` | `[DET]` | Drawing check, owner and date | 圖則核對、責任人及日期 |
| `tools/release_gate.py` | `[HUM]` record | Records two-step release; never sends | 記錄兩步放行；不發送 |
| `tools/check_register.py` | `[DET]` | Cell-by-cell comparison with answer keys | 與答案表逐格比對 |
| `tools/build_package.py` | `[DET]` | Builds the cases from their source; refreshes the skill copies | 生成個案；更新 skill 內的程式副本 |
| `teaching_package/case*/`, `instructor/` | — | Demonstration data and answer keys. **Shared on Drive, never committed.** | 示範資料及答案表，**只在 Drive，不提交** |
| `tools/verify.py` | `[DET]` | Re-checks everything from a clean copy | 由乾淨副本重驗 |
| `input/`, `outputs/` | — | Your own runs. **Never committed.** | 自己的運行資料，**不提交** |

## 3. Data handling / 資料處理
| English | 繁體中文 |
|---|---|
| Demonstration data is not committed. It is fictitious, uses the reserved `.test` domain and neutral organisation names, and is shared on Drive. | 示範資料不提交 Git；內容虛構、電郵用保留網域 `.test`、機構用中性代號，另在 Drive 分享。 |
| Real correspondence is confidential. Check company policy and tool terms before using any. | 真實函件屬機密；使用前先查公司政策及工具條款。 |
| No mailbox connection is part of this skill. | 本 skill 不包括任何郵箱連接。 |

## 4. Environment and run / 環境及執行
Python 3.10 or later, standard library only. Run from the repository root. Python 3.10 或以上，只用標準函式庫；於 repo 根目錄執行。

```bash
python tools/verify.py
python tools/next_steps.py --register outputs/rfi_register.csv --drawings input/drawing_list.csv --out outputs --as-of YYYY-MM-DD
python tools/release_gate.py status --drafts outputs/drafts.md --log outputs/release_log.csv
```
