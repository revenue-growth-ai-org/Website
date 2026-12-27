// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// Accurate <lastmod>: date each page's content last changed.
const LASTMOD = {
  'https://www.revenue-growth.ai/': '2026-12-26',
  'https://www.revenue-growth.ai/platform': '2026-12-26',
  'https://www.revenue-growth.ai/platform/architecture': '2026-12-26',
  'https://www.revenue-growth.ai/founder': '2026-12-26',
  'https://www.revenue-growth.ai/privacy-policy': '2026-12-19',
  'https://www.revenue-growth.ai/insights/': '2026-12-26',
  'https://www.revenue-growth.ai/insights/build-vs-buy-ai-agents-revops/': '2026-12-19',
  'https://www.revenue-growth.ai/insights/cuban-custom-revops-embed/': '2026-12-19',
  'https://www.revenue-growth.ai/insights/fractional-ai-gtm-embed/': '2026-12-19',
  'https://www.revenue-growth.ai/insights/grok-bot-for-business/': '2026-12-19',
  'https://www.revenue-growth.ai/insights/gtm-engineer-vs-agency-vs-full-time/': '2026-12-19',
  'https://www.revenue-growth.ai/insights/per-task-automation-billing/': '2026-12-19',
};

export default defineConfig({
  site: 'https://www.revenue-growth.ai',
  output: 'static',
  build: { format: 'file' },
  trailingSlash: 'ignore',
  integrations: [
    sitemap({
      filter: (page) => !page.endsWith('/404/') && !page.endsWith('/404') && !page.endsWith('/404.html'),
      serialize(item) {
        // Insights pages are served at their trailing-slash URLs (see scripts/postbuild.py).
        const u = new URL(item.url);
        if ((u.pathname === '/insights' || u.pathname.startsWith('/insights/')) && !u.pathname.endsWith('/')) {
          u.pathname += '/';
          item.url = u.href;
        }
        const lastmod = LASTMOD[item.url];
        if (lastmod) item.lastmod = lastmod;
        return item;
      },
    }),
  ],
});
