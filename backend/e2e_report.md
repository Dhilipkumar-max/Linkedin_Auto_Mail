# E2E Test Execution Report

## 🟢 Status: PASSED
All End-to-End workflow verifications passed successfully.

## Pytest Output
```text
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.1.1, pluggy-1.6.0
rootdir: D:\React\Internship Retrive\backend
configfile: pyproject.toml
plugins: anyio-4.10.0, asyncio-1.4.0, cov-7.1.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 3 items

tests\backend\e2e\test_full_pipeline.py .                                [ 33%]
tests\backend\e2e\test_production_config.py .                            [ 66%]
tests\backend\e2e\test_recovery.py .                                     [100%]

============================== warnings summary ===============================
C:\Users\Dilip Kumar\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages\starlette\formparsers.py:12
  C:\Users\Dilip Kumar\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages\starlette\formparsers.py:12: PendingDeprecationWarning: Please use `import python_multipart` instead.
    import multipart

tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
tests/backend/e2e/test_recovery.py::test_ai_recovery_pipeline
  C:\Users\Dilip Kumar\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages\sqlalchemy\sql\schema.py:3596: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    return util.wrap_callable(lambda ctx: fn(), fn)  # type: ignore

tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
  D:\React\Internship Retrive\backend\app\services\parser\metrics.py:45: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    self.last_run = datetime.utcnow()

tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
  D:\React\Internship Retrive\backend\app\services\recruiter\metrics.py:46: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    self.last_run = datetime.utcnow()

tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
tests/backend/e2e/test_recovery.py::test_ai_recovery_pipeline
  D:\React\Internship Retrive\backend\app\services\ai\metrics.py:45: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    self.last_run = datetime.utcnow()

tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
  D:\React\Internship Retrive\backend\app\services\notifications\templates\__init__.py:33: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),

tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
  D:\React\Internship Retrive\backend\app\services\notifications\metrics.py:44: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    self.last_email_sent = datetime.utcnow()

tests/backend/e2e/test_full_pipeline.py::test_full_internwatch_pipeline
tests/backend/e2e/test_production_config.py::test_production_config_pipeline
  D:\React\Internship Retrive\backend\app\services\notifications\pipeline.py:172: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    existing.sent_at = datetime.datetime.utcnow()

tests/backend/e2e/test_recovery.py::test_ai_recovery_pipeline
  D:\React\Internship Retrive\backend\app\services\ai\metrics.py:52: DeprecationWarning: datetime.datetime.utcnow() is deprecated and scheduled for removal in a future version. Use timezone-aware objects to represent datetimes in UTC: datetime.datetime.now(datetime.UTC).
    self.last_run = datetime.utcnow()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=============================== tests coverage ================================
______________ coverage: platform win32, python 3.13.14-final-0 _______________

Name                                               Stmts   Miss  Cover
----------------------------------------------------------------------
app\api\__init__.py                                    0      0   100%
app\api\ai.py                                         20      5    75%
app\api\dashboard.py                                  47     47     0%
app\api\deps.py                                       17     17     0%
app\api\discovery.py                                  20      9    55%
app\api\linkedin.py                                   35     35     0%
app\api\notifications.py                              34     14    59%
app\api\parser.py                                     20      5    75%
app\api\recruiter.py                                  20      5    75%
app\api\scheduler.py                                  41     41     0%
app\api\settings.py                                   19     19     0%
app\api\users.py                                      23     23     0%
app\services\__init__.py                               0      0   100%
app\services\ai\metrics.py                            57     17    70%
app\services\ai\pipeline.py                           89     10    89%
app\services\ai\providers.py                          52     22    58%
app\services\dashboard.py                             97     41    58%
app\services\export.py                                28     28     0%
app\services\jobs.py                                  99     99     0%
app\services\linkedin\discovery.py                   142    120    15%
app\services\linkedin\health.py                       39     30    23%
app\services\linkedin\providers\base.py               12      3    75%
app\services\linkedin\providers\playwright.py         61     45    26%
app\services\linkedin\session.py                     128     94    27%
app\services\notifications\metrics.py                 50     15    70%
app\services\notifications\pipeline.py               122     45    63%
app\services\notifications\providers.py               60     24    60%
app\services\notifications\templates\__init__.py      15      0   100%
app\services\parser\engine.py                         49      6    88%
app\services\parser\metrics.py                        39      9    77%
app\services\parser\pipeline.py                       91     16    82%
app\services\recruiter\engine.py                      35     12    66%
app\services\recruiter\metrics.py                     43     13    70%
app\services\recruiter\pipeline.py                    98     30    69%
app\services\scheduler.py                            119    119     0%
app\services\settings.py                              88     45    49%
app\services\user.py                                  47     47     0%
----------------------------------------------------------------------
TOTAL                                               1956   1110    43%
Coverage JSON written to file coverage.json
======================= 3 passed, 22 warnings in 6.86s ========================

```
