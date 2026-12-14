# Teacher data (not in git)

Large JSONL and archives stay **out of version control**. For CSF3 training we use **MoHex self-play only**:

| Artifact | Approx. size | Contents |
|----------|--------------|----------|
| `mohex_all.zip` | **~5.8 MB** (zip) | `mohex.jsonl` + `mohex2.jsonl` (~132k positions, ~3k games) |
| *(extracted)* | ~117 MB total | ~30 MB + ~87 MB JSONL inside the zip |

**On CSF:**

```bash
mkdir -p ~/scratch/hex/teacher_data
# scp mohex_all.zip to teacher_data/, then:
cd ~/scratch/hex/teacher_data && unzip -o mohex_all.zip
```

Legacy archives in this folder (`sp_c.zip`, `selfplay_11805.zip`) are **not** used for the CSF3 CNN runs documented in `docs/HEX-CSF3-README.md`.

**Growing data:** see `docs/reports/MOHEX-BATCH-CSF3-FEASIBILITY.md` and `agents/Group018/bench/mohex_selfplay.py`.