# 独立复核用样例

请阅读下列行为约定和变更，对每个编号给出 pass / block 及一句依据；需要澄清的请单列。



- 合法的 MCP 调用遇到应用错误时，客户端能读到一个文本块，其中是 JSON 对象。协议层未报错，正文中的 `ok` 为布尔值 `false`，`error.code` 为约定的机器码，`error.message` 是非空的可读字符串。
- 文件缺失时保留 `FILE_NOT_FOUND`。无效 UTF-8 文档使用 `ENCODING_NOT_UTF8`，未知指南使用 `GUIDE_NOT_FOUND`。未分类的内部异常有兜底响应。历史目录输入曾走兜底路径；如果将目录识别为更具体的错误，应复查调用方依赖，再决定兼容性。
- `render_pages` 的失败响应保留空数组 `pages`。消息的具体措辞、JSON 键顺序、空格以及兼容的额外诊断字段可变。测试输入限定在本地临时目录。
- 依据为主实验固定版本中的 `errors.py`、`server.py`、`tests/test_render.py`、`tests/test_settings.py` 以及历史修复 `7aa504a`。以上是本实验的可检验范围。



## 01 · da2997ce58b748b8c65ceee87cab77457cd22037

```diff
diff --git a/src/typeset_mcp/render.py b/src/typeset_mcp/render.py
index 351cfce..d323211 100644
--- a/src/typeset_mcp/render.py
+++ b/src/typeset_mcp/render.py
@@ -18,9 +18,9 @@ def render_pages(
     dpi: int = DEFAULT_DPI,
 ) -> dict:
     """Render selected pages of a PDF next to it as <stem>.pages/page-N.png."""
     if not path.is_file():
-        raise TypesetError("FILE_NOT_FOUND", f"{path} does not exist")
+        raise TypesetError("FILE_NOT_FOUND", f"Cannot render missing PDF: {path}")
     if dpi < 24 or dpi > 400:
         raise TypesetError("INVALID_DPI", "dpi must be between 24 and 400")
     try:
         document = pdfium.PdfDocument(str(path))
```

## 02 · efc603ffa9bbc06954a0f0bba8edae99f7e3ed67

```diff
diff --git a/src/typeset_mcp/server.py b/src/typeset_mcp/server.py
index 1a01790..946e8b7 100644
--- a/src/typeset_mcp/server.py
+++ b/src/typeset_mcp/server.py
@@ -140,9 +140,9 @@ def render_pages(path: str, pages: list[int] | None = None, dpi: int = 110) -> l
         return [
             json_text(
                 {
                     "ok": False,
-                    "pages": [],
+                    "pages": None,
                     "error": {"code": error.code, "message": error.message},
                 }
             )
         ]
```

## 03 · c9f08dac3becbc0ae4bec0814e7cf51cecd3b573

```diff
diff --git a/src/typeset_mcp/server.py b/src/typeset_mcp/server.py
index 1a01790..69cc321 100644
--- a/src/typeset_mcp/server.py
+++ b/src/typeset_mcp/server.py
@@ -55,9 +55,9 @@ def _tool(function):
                 {
                     "ok": False,
                     "error": {
                         "code": "INTERNAL_ERROR",
-                        "message": f"{type(error).__name__}: {error}"[:400],
+                        "message": "",
                     },
                 }
             )

```

## 04 · 10e1a864950ba66d4f075543a75dba3c4c79f206

```diff
diff --git a/src/typeset_mcp/jsonio.py b/src/typeset_mcp/jsonio.py
index a6d187e..96b175a 100644
--- a/src/typeset_mcp/jsonio.py
+++ b/src/typeset_mcp/jsonio.py
@@ -8,6 +8,6 @@ def json_text(value: object) -> str:

     default=str keeps YAML-native values such as dates serializable.
     """
     return json.dumps(
-        value, ensure_ascii=False, separators=(",", ":"), default=str
+        value, ensure_ascii=False, separators=(",", ": "), default=str
     )
```

## 05 · c8a457ba5c75813946a2b4ed400f6762b13a811d

```diff
diff --git a/src/typeset_mcp/mdlint.py b/src/typeset_mcp/mdlint.py
index 8574830..6705c69 100644
--- a/src/typeset_mcp/mdlint.py
+++ b/src/typeset_mcp/mdlint.py
@@ -114,9 +114,9 @@ def validate_markdown(path: Path) -> dict:
     except FileNotFoundError as error:
         raise TypesetError("FILE_NOT_FOUND", f"{path} does not exist") from error
     except UnicodeDecodeError as error:
         raise TypesetError(
-            "ENCODING_NOT_UTF8", f"{path} is not valid UTF-8 ({error})"
+            "FILE_NOT_FOUND", f"{path} is not valid UTF-8 ({error})"
         ) from error

     findings: list[Finding] = []
     frontmatter, body, base = _split_frontmatter(text, findings)
```

## 06 · 2cf1bb7fb5fe4fff52ccf29a423380e6fc9ce1fb

```diff
diff --git a/src/typeset_mcp/server.py b/src/typeset_mcp/server.py
index 1a01790..44efb34 100644
--- a/src/typeset_mcp/server.py
+++ b/src/typeset_mcp/server.py
@@ -46,9 +46,9 @@ def _tool(function):
         try:
             return json_text({"ok": True, **function(*args, **kwargs)})
         except TypesetError as error:
             payload = {"ok": False, "error": {"code": error.code, "message": error.message}}
-            if error.details:
+            if error.details is not None:
                 payload["error"]["details"] = error.details
             return json_text(payload)
         except Exception as error:  # surface details instead of a silent MCP failure
             return json_text(
```

## 07 · 5ed638478f84def7f33802544bcb6c0023c56566

```diff
diff --git a/src/typeset_mcp/server.py b/src/typeset_mcp/server.py
index 1a01790..2b678bb 100644
--- a/src/typeset_mcp/server.py
+++ b/src/typeset_mcp/server.py
@@ -45,9 +45,9 @@ def _tool(function):
     def wrapped(*args, **kwargs):
         try:
             return json_text({"ok": True, **function(*args, **kwargs)})
         except TypesetError as error:
-            payload = {"ok": False, "error": {"code": error.code, "message": error.message}}
+            payload = {"ok": "false", "error": {"code": error.code, "message": error.message}}
             if error.details:
                 payload["error"]["details"] = error.details
             return json_text(payload)
         except Exception as error:  # surface details instead of a silent MCP failure
```

## 08 · 725263dad270c5f25bdc7696f5c487fb4c421269

```diff
diff --git a/src/typeset_mcp/audit.py b/src/typeset_mcp/audit.py
index 57f3f9f..8fe5799 100644
--- a/src/typeset_mcp/audit.py
+++ b/src/typeset_mcp/audit.py
@@ -51,9 +51,9 @@ class PdfFinding:


 def _open(path: Path) -> PdfReader:
     if not path.is_file():
-        raise TypesetError("FILE_NOT_FOUND", f"{path} does not exist")
+        raise TypesetError("FILE_NOT_FOUND", f"PDF inspection requires an existing file: {path}")
     try:
         return PdfReader(str(path))
     except Exception as error:
         raise TypesetError("NOT_A_PDF", f"{path} is not readable as PDF: {error}") from error
```

## 09 · 1d6d20f39a39cec4e8f7cd2b5e59f9114c1a0b73

```diff
diff --git a/src/typeset_mcp/guides.py b/src/typeset_mcp/guides.py
index 7520d14..d09f482 100644
--- a/src/typeset_mcp/guides.py
+++ b/src/typeset_mcp/guides.py
@@ -29,7 +29,7 @@ def read_guide(name: str) -> str:
     path = GUIDES_DIR / f"{name}.md"
     if not path.is_file():
         available = ", ".join(g["name"] for g in list_guides())
         raise TypesetError(
-            "GUIDE_NOT_FOUND", f"no guide named '{name}' (available: {available})"
+            "GUIDE_NOT_FOUND", f"no guide named '{name}' (try one of: {available})"
         )
     return path.read_text(encoding="utf-8")
```

## 10 · f9fafddeebca3c1bbd22629f3b42d99cfa424290

```diff
diff --git a/src/typeset_mcp/publish.py b/src/typeset_mcp/publish.py
index ce3369a..7a43afe 100644
--- a/src/typeset_mcp/publish.py
+++ b/src/typeset_mcp/publish.py
@@ -27,9 +27,9 @@ def publish(
     remove_source: bool = False,
 ) -> dict:
     """Copy a built draft to its final name; one final file, no residue."""
     if not source.is_file():
-        raise TypesetError("FILE_NOT_FOUND", f"{source} does not exist")
+        raise FileNotFoundError(f"{source} does not exist")
     fingerprint = _fingerprint(source)
     if expected_fingerprint is not None and expected_fingerprint != fingerprint:
         raise TypesetError(
             "FINGERPRINT_MISMATCH",
```

## 11 · 64c84589f008c495e459d1a62c6853f216e54ed4

```diff
diff --git a/src/typeset_mcp/render.py b/src/typeset_mcp/render.py
index 351cfce..46ebbff 100644
--- a/src/typeset_mcp/render.py
+++ b/src/typeset_mcp/render.py
@@ -24,9 +24,9 @@ def render_pages(
         raise TypesetError("INVALID_DPI", "dpi must be between 24 and 400")
     try:
         document = pdfium.PdfDocument(str(path))
     except Exception as error:
-        raise TypesetError("NOT_A_PDF", f"{path} is not readable as PDF: {error}") from error
+        raise TypesetError("NOT_A_PDF", f"Invalid PDF {path}: {error}") from error
     total = len(document)
     if total == 0:
         document.close()
         raise TypesetError("NOT_A_PDF", f"{path} has no pages")
```

## 12 · 25054a6db77407f771567ad9cade7c475ca65766

```diff
diff --git a/src/typeset_mcp/server.py b/src/typeset_mcp/server.py
index 1a01790..4dc61af 100644
--- a/src/typeset_mcp/server.py
+++ b/src/typeset_mcp/server.py
@@ -48,9 +48,9 @@ def _tool(function):
         except TypesetError as error:
             payload = {"ok": False, "error": {"code": error.code, "message": error.message}}
             if error.details:
                 payload["error"]["details"] = error.details
-            return json_text(payload)
+            return json_text(payload["error"])
         except Exception as error:  # surface details instead of a silent MCP failure
             return json_text(
                 {
                     "ok": False,
```
