# DataMites Clone (Astro + Tailwind CSS)

A static Astro 5 + Tailwind CSS v4 replication of [https://datamites.com/](https://datamites.com/) covering all **97 core pages** discovered from the sitemap and homepage navigation.

## What's Included

- **97 core pages** replicated into static Astro routes under `src/pages/`:
  - Homepage (`/`)
  - All core course hubs and specializations: Data Science, Artificial Intelligence, Machine Learning, Deep Learning, Python, R Programming, Data Analytics, Data Engineering, MLOps, Tableau, Power BI, TensorFlow, Data Mining, IoT
  - Career & learning pages: Corporate Training, Bootcamps, Internships, Eligibility Tests, Demo Class, Career Counseling, Placement Assistance, Webinars, Blog & featured posts
  - Company & policy pages: About Us, Reviews, Offers, Contact, Careers, Research, Affiliate Program, Partners Program, Refer & Earn, Bank Details, FAQs, Privacy Policy, Refund Policy, Rescheduling Policy, Terms & Conditions
- **Shared layout & assets**:
  - `src/layouts/Layout.astro`
  - `src/components/Header.astro` & `src/components/Footer.astro`
  - `public/resource/css/styles-all.css` and core JS (`jquery.min.js`, `javascript-all.js`, `main.js`) with relative URLs resolved to `https://datamites.com/`
- **Scope note**: The live sitemap contains 2,234 total URLs, of which ~1,761 are city/country SEO landing page variants and ~292 are individual webinar detail pages. This repository replicates the **97 unique core pages** to keep the codebase clean and maintainable.

## Development

```bash
npm install
npm run dev      # Start local dev server
npm run build    # Build static site to dist/
npm run preview  # Preview the production build
```

## Tech Stack

- [Astro 5](https://astro.build/)
- [Tailwind CSS v4](https://tailwindcss.com/) (`@tailwindcss/vite`)
- Python 3 scraper (`scripts/scrape.py`) & page generator (`scripts/generate_pages.py`)
