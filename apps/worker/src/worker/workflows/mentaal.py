import mistralai.workflows as workflows
from pydantic import BaseModel, Field


class MentaalImportInput(BaseModel):
    patient_url: str = Field(min_length=1)
    dry_run: bool = False


class MentaalPdfSummary(BaseModel):
    title: str
    source_url: str
    content: str


class MentaalImportOutput(BaseModel):
    imported: int
    dry_run: bool
    results: list[MentaalPdfSummary]


@workflows.activity(retry_policy_max_attempts=1)
async def fetch_and_store_mentaal_pdfs(patient_url: str) -> list[MentaalPdfSummary]:
    with workflows.workflow.unsafe.imports_passed_through():
        import io
        import os
        import re
        from datetime import datetime, timezone
        from pathlib import Path

        from db.engine import get_session_maker
        from db.models.mentaal_result import MentaalResult
        from playwright.async_api import async_playwright
        from pypdf import PdfReader

    email = os.environ.get("MENTAAL_EMAIL")
    password = os.environ.get("MENTAAL_PASSWORD")
    if not email or not password:
        raise RuntimeError("MENTAAL_EMAIL and MENTAAL_PASSWORD must be set")

    summaries: list[MentaalPdfSummary] = []
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()
        await page.goto(patient_url, wait_until="domcontentloaded")
        await page.wait_for_timeout(1500)

        if await page.locator("input[type=password]").count():
            await page.locator("input[type=email]").fill(email)
            await page.locator("input[type=password]").fill(password)
            await page.locator("button[type=submit], input[type=submit]").first.click()
            await page.wait_for_load_state("domcontentloaded")
            if await page.locator("input[type=password]").count():
                raise RuntimeError("Mentaal login failed")
            await page.goto(patient_url, wait_until="domcontentloaded")

        links = await page.locator("a").evaluate_all(
            "(anchors) => anchors.map((anchor) => ({ href: anchor.href, text: anchor.innerText }))"
        )
        pdf_links = [
            link
            for link in links
            if re.search(r"(\.pdf|/pdf|export)", link["href"], re.IGNORECASE)
        ]

        for link in pdf_links:
            response = await context.request.get(link["href"])
            if not response.ok:
                continue
            reader = PdfReader(io.BytesIO(await response.body()))
            content = "\n".join(page.extract_text() or "" for page in reader.pages)
            summaries.append(
                MentaalPdfSummary(
                    title=link["text"].strip() or "Résultat Mentaal",
                    source_url=link["href"],
                    content=content,
                )
            )

        if not summaries:
            download_buttons = page.get_by_role("button", name=re.compile(r"pdf|export", re.IGNORECASE))
            if await download_buttons.count():
                async with page.expect_download() as download_info:
                    await download_buttons.first.click()
                download = await download_info.value
                path = await download.path()
                if path:
                    reader = PdfReader(io.BytesIO(Path(path).read_bytes()))
                    content = "\n".join(page.extract_text() or "" for page in reader.pages)
                    summaries.append(
                        MentaalPdfSummary(
                            title=download.suggested_filename,
                            source_url=download.url or download.suggested_filename,
                            content=content,
                        )
                    )

        await browser.close()

    async with get_session_maker()() as session:
        for summary in summaries:
            await session.merge(
                MentaalResult(
                    source_url=summary.source_url,
                    patient_url=patient_url,
                    title=summary.title,
                    content=summary.content,
                    updated_at=datetime.now(timezone.utc),
                )
            )
        await session.commit()

    return summaries


@workflows.workflow.define(name="import_mentaal_pdfs")
class ImportMentaalPdfs:
    @workflows.workflow.entrypoint
    async def run(self, data: MentaalImportInput) -> MentaalImportOutput:
        if data.dry_run:
            return MentaalImportOutput(imported=0, dry_run=True, results=[])
        results = await fetch_and_store_mentaal_pdfs(data.patient_url)
        return MentaalImportOutput(imported=len(results), dry_run=False, results=results)
