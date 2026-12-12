import puppeteer from "@cloudflare/puppeteer";

const TARGET_URL = "https://singlcleek.site";
const EMAIL_SELECTOR = 'input[type="email"]';
const BUTTON_SELECTOR = 'button[type="submit"]';
const CYCLES_PER_TRIGGER = 5;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const generateEmail = (index) => {
  const rand = Math.random().toString(36).substring(2, 9);
  return `user_${Date.now()}_${index}_${rand}@example.com`;
};

async function runAutomation(env) {
  const browser = await puppeteer.launch(env.MYBROWSER);
  const page = await browser.newPage();
  const client = await page.createCDPSession();

  try {
    for (let i = 1; i <= CYCLES_PER_TRIGGER; i++) {
      const email = generateEmail(i);
      try {
        await client.send("Network.clearBrowserCookies");
        await client.send("Storage.clearDataForOrigin", {
          origin: TARGET_URL,
          storageTypes: "all",
        });

        await page.goto(TARGET_URL, { waitUntil: "domcontentloaded", timeout: 30000 });
        await page.waitForSelector(EMAIL_SELECTOR, { visible: true, timeout: 15000 });
        await page.type(EMAIL_SELECTOR, email);
        await page.click(BUTTON_SELECTOR);

        await sleep(3000);
        console.log(`Cycle ${i} done: ${email}`);
      } catch (err) {
        console.error(`Cycle ${i} error: ${err.message}`);
      }
      await sleep(2000);
    }
  } finally {
    await browser.close();
  }
}

export default {
  async fetch(request, env) {
    await runAutomation(env);
    return new Response("Batch completed.");
  },
  async scheduled(event, env, ctx) {
    ctx.waitUntil(runAutomation(env));
  },
};
