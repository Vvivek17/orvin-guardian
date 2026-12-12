"""Optional browser smoke test. Requires playwright and its Chromium runtime."""
import json
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

BASE = os.getenv('GUARDIAN_TEST_URL', 'http://127.0.0.1:8000')
ROOT = Path(__file__).resolve().parents[1]
ART = ROOT/'artifacts'
ART.mkdir(exist_ok=True)
errors=[]
steps=[]
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True, args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1080},device_scale_factor=1)
    page.on('pageerror',lambda err:errors.append(str(err)))
    page.goto(BASE)
    expect(page.get_by_role('heading',name='Review studio.')).to_be_visible()
    expect(page.get_by_role('button',name='Review change',exact=True)).to_be_visible()
    page.screenshot(path=str(ART/'01-review-studio.png'),full_page=True)
    steps.append('Clean isolated workspace loads without JavaScript errors')
    page.get_by_role('button',name='Load demo experiences',exact=True).click()
    expect(page.get_by_text('Experience saved.',exact=True)).not_to_be_visible()
    expect(page.locator('.candidate')).to_have_count(2)
    steps.append('User-triggered synthetic memory seeding refreshes scope candidates')
    page.get_by_role('button',name='Review change',exact=True).click()
    expect(page.get_by_role('heading',name='Worker capacity boundary changed')).to_be_visible()
    expect(page.get_by_text('Hold for remediation',exact=True)).to_be_visible()
    expect(page.locator('.score>b')).to_have_text('79')
    steps.append('Memory-informed review renders priority 79 and evidence-linked finding')
    page.screenshot(path=str(ART/'02-evidence-review.png'),full_page=True)
    page.get_by_role('button',name='Regression check',exact=False).click()
    page.get_by_role('button',name='Run controlled check',exact=True).click()
    expect(page.get_by_text('Focused Checks Passed',exact=True)).to_be_visible()
    expect(page.get_by_text('exit 1',exact=True)).to_be_visible()
    expect(page.get_by_text('exit 0',exact=True)).to_be_visible()
    steps.append('Real trusted fixture check displays before fail / patched pass')
    page.screenshot(path=str(ART/'03-regression-guard.png'),full_page=True)
    page.get_by_role('button',name='Compare memory',exact=True).click()
    expect(page.get_by_role('heading',name='Without experience',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='With relevant memory',exact=True)).to_be_visible()
    expect(page.locator('.score>b')).to_have_text(['44','79'])
    steps.append('Controlled comparison renders actual 44/79 outputs')
    page.screenshot(path=str(ART/'04-learning-lab.png'),full_page=True)
    page.get_by_role('button',name='Memory library',exact=False).first.click()
    expect(page.get_by_role('heading',name='Memory library.')).to_be_visible()
    page.locator('.memory-card-top').first.click()
    expect(page.get_by_role('button',name='Sync to Hindsight',exact=True)).to_be_disabled()
    steps.append('Memory library exposes actual local-only provenance and disables cloud action without configuration')
    page.screenshot(path=str(ART/'05-memory-library.png'),full_page=True)
    page.get_by_role('button',name='Release desk',exact=True).click()
    expect(page.get_by_role('heading',name='Release desk.')).to_be_visible()
    expect(page.locator('.walkthrough-step')).to_have_count(4)
    expect(page.locator('.catalog-grid>button')).to_have_count(9)
    expect(page.locator('.walkthrough-step.observed')).to_have_count(3)
    page.screenshot(path=str(ART/'07-release-desk.png'),full_page=True)
    steps.append('Release desk derives milestones from real retained/compared/checked state, without claiming cloud confirmation')
    with page.expect_download() as download_info:
        page.get_by_role('button',name='Export PR report',exact=True).click()
    report=download_info.value
    assert report.suggested_filename=='guardian-review.md'
    assert 'not an outage probability' in Path(report.path()).read_text()
    steps.append('Authenticated PR Markdown report downloads with actual review evidence and limitations')
    page.locator('.catalog-grid>button').filter(has_text='New secret reference').click()
    page.get_by_role('button',name='Review change',exact=True).click()
    expect(page.get_by_role('heading',name='New secret reference needs deployment evidence',exact=True)).to_be_visible()
    expect(page.get_by_label('Change intelligence')).to_be_visible()
    steps.append('New secret-reference scenario renders uncertainty-aware evidence and the factor breakdown')
    page.reload()
    expect(page.get_by_role('heading',name='Review studio.')).to_be_visible()
    expect(page.locator('.stat-card').nth(1).locator('strong')).to_have_text('3')
    steps.append('Browser reload preserves session and persisted incidents')
    page.set_viewport_size({'width':390,'height':844})
    page.get_by_role('button',name='Open navigation',exact=True).click()
    expect(page.locator('.sidebar')).to_have_class('sidebar visible')
    page.get_by_role('button',name='Learning lab',exact=False).first.click()
    expect(page.get_by_role('heading',name='Learning lab.')).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Horizontal overflow'
    page.screenshot(path=str(ART/'06-mobile.png'),full_page=True)
    steps.append('390px mobile navigation and layout work without horizontal overflow')
    page.get_by_role('button',name='Open navigation',exact=True).click()
    page.get_by_role('button',name='Release desk',exact=True).click()
    expect(page.get_by_role('heading',name='Release desk.')).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Release desk mobile overflow'
    page.screenshot(path=str(ART/'08-release-desk-mobile.png'),full_page=True)
    steps.append('Release desk walkthrough, scenario catalog, and factors fit a 390px mobile viewport')
    browser.close()
report={'base_url':BASE,'steps':steps,'javascript_errors':errors,'status':'passed' if not errors else 'failed'}
(ART/'browser-smoke.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
assert not errors,errors
