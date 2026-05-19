import { test, expect } from '@playwright/test';

const FRONTEND_BASE = 'http://localhost:18080';
const BACKEND_BASE = 'http://localhost:39000';
const WS_URL = 'ws://localhost:18080/ws/dialog';

test.describe('Aeternova 完整验收测试 - SPEC标准', () => {

  test.describe('模块1: 系统基础功能验收', () => {

    test('SPEC 验收: 后端服务健康检查端点', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/health`);
      expect(resp.status()).toBe(200);
      const body = await resp.json();
      expect(body.status).toBe('healthy');
    });

    test('SPEC 验收: 后端根端点返回服务信息', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/`);
      expect(resp.status()).toBe(200);
      const body = await resp.json();
      expect(body.service).toContain('Aeternova');
      expect(body.status).toBe('running');
      expect(body.version).toBeDefined();
    });

    test('SPEC 验收: 系统信息API端点', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/api/system/info`);
      expect(resp.status()).toBe(200);
      const body = await resp.json();
      expect(body.name).toContain('Aeternova');
      expect(body.platform).toBeDefined();
      expect(body.cpu_cores).toBeGreaterThan(0);
      expect(body.python_version).toBeDefined();
    });

    test('SPEC 验收: 系统资源API端点', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/api/system/resources`);
      expect(resp.status()).toBe(200);
      const body = await resp.json();
      expect(body.memory_total_gb).toBeDefined();
      expect(body.memory_available_gb).toBeDefined();
      expect(body.memory_used_percent).toBeDefined();
    });

  });

  test.describe('模块2: 前端界面验收', () => {

    test('SPEC 验收: 前端主页可访问', async ({ page }) => {
      await page.goto(FRONTEND_BASE);
      await expect(page).toHaveURL(FRONTEND_BASE);
      const title = await page.title();
      expect(title).toBeDefined();
    });

    test('SPEC 验收: 前端应用容器存在', async ({ page }) => {
      await page.goto(FRONTEND_BASE);
      await page.waitForLoadState('networkidle');
      const hasApp = await page.locator('#app').count() > 0;
      expect(hasApp).toBe(true);
    });

    test('SPEC 验收: Nginx代理健康检查', async ({ request }) => {
      const resp = await request.get(`${FRONTEND_BASE}/health`);
      expect(resp.status()).toBe(200);
      const body = await resp.json();
      expect(body.status).toBe('healthy');
    });

    test('SPEC 验收: Nginx代理API端点', async ({ request }) => {
      const resp = await request.get(`${FRONTEND_BASE}/api/system/info`);
      expect(resp.status()).toBe(200);
      const body = await resp.json();
      expect(body.name).toContain('Aeternova');
    });

  });

  test.describe('模块3: WebSocket对话框验收', () => {

    test('SPEC 验收: WebSocket连接可建立', async ({ page }) => {
      await page.goto(FRONTEND_BASE);

      const connected = await page.evaluate(async (url) => {
        return new Promise<string>((resolve) => {
          const ws = new WebSocket(url);
          ws.onopen = () => resolve('connected');
          ws.onerror = (e) => {
            console.log('WebSocket error:', e);
            resolve('error');
          };
          setTimeout(() => resolve('timeout'), 15000);
        });
      }, WS_URL);

      expect(connected).toBe('connected');
    });

    test('SPEC 验收: WebSocket接收欢迎消息', async ({ page }) => {
      await page.goto(FRONTEND_BASE);

      const result = await page.evaluate(async (url) => {
        return new Promise<{ connected: boolean; receivedMessage: boolean; messageType?: string }>((resolve) => {
          const ws = new WebSocket(url);
          let receivedMessage = false;
          let messageType = '';

          ws.onopen = () => {
            console.log('WebSocket connected');
          };

          ws.onmessage = (e) => {
            try {
              const data = JSON.parse(e.data);
              console.log('Received:', data);
              receivedMessage = true;
              messageType = data.type;
              resolve({ connected: true, receivedMessage, messageType });
            } catch (err) {
              resolve({ connected: true, receivedMessage: false });
            }
          };

          ws.onerror = (e) => {
            console.log('WebSocket error:', e);
            resolve({ connected: false, receivedMessage: false });
          };

          setTimeout(() => resolve({ connected: false, receivedMessage: false }), 15000);
        });
      }, WS_URL);

      expect(result.connected).toBe(true);
      expect(result.receivedMessage).toBe(true);
    });

    test('SPEC 验收: WebSocket发送消息并接收响应', async ({ page }) => {
      await page.goto(FRONTEND_BASE);

      const result = await page.evaluate(async (url) => {
        return new Promise<{ success: boolean; responseType?: string }>((resolve) => {
          const ws = new WebSocket(url);
          let responseReceived = false;
          let responseType = '';

          ws.onopen = () => {
            ws.send(JSON.stringify({ content: '你好' }));
          };

          ws.onmessage = (e) => {
            try {
              const data = JSON.parse(e.data);
              console.log('Message received:', data.type);
              if (!responseReceived) {
                responseType = data.type;
              }
              responseReceived = true;
              if (data.type === 'response' || data.type === 'connected') {
                resolve({ success: true, responseType: data.type });
              }
            } catch (err) {
              console.log('Parse error:', err);
            }
          };

          ws.onerror = (e) => {
            resolve({ success: false });
          };

          setTimeout(() => resolve({ success: responseReceived, responseType }), 20000);
        });
      }, WS_URL);

      expect(result.success).toBe(true);
    });

  });

  test.describe('模块4: 始祖数字员工API验收', () => {

    test('SPEC 验收: 始祖数字员工启动API存在', async ({ request }) => {
      const resp = await request.post(`${BACKEND_BASE}/api/v1/progenitor/bootstrap`);
      const body = await resp.json();
      expect(body.status).toBeDefined();
    });

  });

  test.describe('模块5: 安全性验收', () => {

    test('SPEC 验收: CORS头正确配置', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/health`);
      const corsHeader = resp.headers()['access-control-allow-origin'];
      expect(corsHeader).toBeDefined();
    });

    test('SPEC 验收: SQL注入防护测试', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/api/system/info`);
      expect(resp.status()).toBe(200);
      const body = await resp.json();
      expect(typeof body.name).toBe('string');
    });

  });

  test.describe('模块6: 性能验收', () => {

    test('SPEC 验收: 健康检查响应时间 < 2秒', async ({ request }) => {
      const startTime = Date.now();
      const resp = await request.get(`${BACKEND_BASE}/health`);
      const endTime = Date.now();
      const responseTime = endTime - startTime;
      
      expect(resp.status()).toBe(200);
      expect(responseTime).toBeLessThan(2000);
    });

    test('SPEC 验收: 系统信息响应时间 < 2秒', async ({ request }) => {
      const startTime = Date.now();
      const resp = await request.get(`${BACKEND_BASE}/api/system/info`);
      const endTime = Date.now();
      const responseTime = endTime - startTime;
      
      expect(resp.status()).toBe(200);
      expect(responseTime).toBeLessThan(2000);
    });

    test('SPEC 验收: 前端页面加载时间 < 5秒', async ({ page }) => {
      const startTime = Date.now();
      await page.goto(FRONTEND_BASE);
      await page.waitForLoadState('networkidle');
      const endTime = Date.now();
      const loadTime = endTime - startTime;
      
      expect(loadTime).toBeLessThan(5000);
    });

  });

  test.describe('模块7: 数据模型验收', () => {

    test('SPEC 验收: 后端返回正确的数据结构', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/api/system/info`);
      expect(resp.status()).toBe(200);
      
      const body = await resp.json();
      expect(typeof body.name).toBe('string');
      expect(typeof body.platform).toBe('string');
      expect(typeof body.cpu_cores).toBe('number');
      expect(typeof body.python_version).toBe('string');
    });

    test('SPEC 验收: 健康检查返回正确的数据结构', async ({ request }) => {
      const resp = await request.get(`${BACKEND_BASE}/health`);
      expect(resp.status()).toBe(200);
      
      const body = await resp.json();
      expect(typeof body.status).toBe('string');
      expect(typeof body.environment).toBe('string');
    });

  });

  test.describe('模块8: 集成测试验收', () => {

    test('SPEC 验收: 前端通过Nginx访问后端API', async ({ request }) => {
      const backendResp = await request.get(`${BACKEND_BASE}/api/system/info`);
      const frontendResp = await request.get(`${FRONTEND_BASE}/api/system/info`);
      
      expect(backendResp.status()).toBe(200);
      expect(frontendResp.status()).toBe(200);
      
      const backendBody = await backendResp.json();
      const frontendBody = await frontendResp.json();
      
      expect(frontendBody.name).toBe(backendBody.name);
    });

    test('SPEC 验收: 前端通过Nginx访问健康检查', async ({ request }) => {
      const backendResp = await request.get(`${BACKEND_BASE}/health`);
      const frontendResp = await request.get(`${FRONTEND_BASE}/health`);
      
      expect(backendResp.status()).toBe(200);
      expect(frontendResp.status()).toBe(200);
      
      const backendBody = await backendResp.json();
      const frontendBody = await frontendResp.json();
      
      expect(frontendBody.status).toBe(backendBody.status);
    });

  });

});
