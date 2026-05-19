import { test, expect } from '@playwright/test';

test.describe('Progenitor Guide E2E', () => {

  test('welcome message shows progenitor guide', async ({ page }) => {
    await page.goto('http://localhost:18080/dialog', { timeout: 15000 });
    await expect(page.locator('.el-tag__content')).toHaveText('已连接', { timeout: 10000 });
    const body = await page.locator('#app').textContent();
    expect(body).toContain('始祖数字员工');
    expect(body).toContain('组织架构');
    expect(body).toContain('Agent');
  });

  test('typing "组织" shows org setup flow', async ({ page }) => {
    await page.goto('http://localhost:18080/dialog', { timeout: 15000 });
    await expect(page.locator('.el-tag__content')).toHaveText('已连接', { timeout: 10000 });

    const input = page.locator('.el-input__inner');
    await input.fill('组织');
    await page.locator('button:has-text("发送")').click();
    await page.waitForTimeout(2000);

    const body = await page.locator('#app').textContent();
    expect(body).toContain('组织架构');
    expect(body).toContain('部门');
  });

  test('full org setup flow', async ({ page }) => {
    await page.goto('http://localhost:18080/dialog', { timeout: 15000 });
    await expect(page.locator('.el-tag__content')).toHaveText('已连接', { timeout: 10000 });

    const input = page.locator('.el-input__inner');
    const sendBtn = page.locator('button:has-text("发送")');

    await input.fill('组织');
    await sendBtn.click();
    await page.waitForTimeout(1000);

    await input.fill('技术部');
    await sendBtn.click();
    await page.waitForTimeout(1000);

    await input.fill('市场部');
    await sendBtn.click();
    await page.waitForTimeout(1000);

    await input.fill('完成');
    await sendBtn.click();
    await page.waitForTimeout(2000);

    const body = await page.locator('#app').textContent();
    expect(body).toContain('技术部');
    expect(body).toContain('市场部');
  });

  test('typing "agent" shows agent discovery', async ({ page }) => {
    await page.goto('http://localhost:18080/dialog', { timeout: 15000 });
    await expect(page.locator('.el-tag__content')).toHaveText('已连接', { timeout: 10000 });

    const input = page.locator('.el-input__inner');
    await input.fill('agent');
    await page.locator('button:has-text("发送")').click();
    await page.waitForTimeout(2000);

    const body = await page.locator('#app').textContent();
    expect(body).toContain('Agent');
  });

});
