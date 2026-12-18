# Master Data: Upload Excel

**Upload Excel** on the Master Data page opens *Upload master data*: download the template (blank or the campus's
current data), upload the workbook, check it, import. One workbook has a sheet per list (Schools, Programmes,
Cohorts, Rooms, Faculty, Slots); rows are matched by code, nothing is deleted.

## Where the button shows

| List | Upload Excel |
|---|---|
| Cohorts, Classrooms & labs, Faculty | Shown (with edit rights on every Master Data list) |
| Schools, Programmes, Slots | **Hidden**: these lists are kept by hand with *New …* on the list |

Set per list with `upload: false` in `frontend/src/config/masterData.js`. Hiding the button does not change the
workbook: an upload started from another list still imports every sheet in the file, including Schools,
Programmes and Slots, so cohorts and faculty can link to schools and programmes in the same file.

- **Tests:** `frontend/e2e/master-upload-button.spec.js` (Playwright).
