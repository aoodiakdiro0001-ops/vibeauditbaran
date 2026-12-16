# VibeAuditBaran - production readiness for AI-built apps

**The code works. So why can't the customer buy it?** One command scans a Next.js / React / Vite / Python project for the things that break after launch even when the local tests are green: stub handlers, fake data, undocumented env vars, hard-coded localhost, phantom dependencies, checkout code without error handling and Stripe keys in the wrong place.

```bash
python3 vibeaudit_baran.py ./my-app
python3 vibeaudit_baran.py ./my-app --json --fail-under 20
```

Python 3.8+ standard library only. No API, no account, no network.

## What it checks (six scored categories, 5 points each)

| Category | Checks |
|---|---|
| Stubs & fake UI | `onClick={() => {}}`, handlers that only `console.log`, `mockData`/`dummyData`, `TODO`/`FIXME`, `NotImplementedError`, `alert()` |
| Env contract | every `process.env.X` / `os.environ` vs `.env.example`; built-ins (`NODE_ENV`, `CI`...) ignored; `.env` present but not git-ignored |
| Hard-coded local URLs | `localhost` / `127.0.0.1` outside test files |
| Dependency integrity | declared vs locked packages (phantoms), `*`/`latest` specs, missing lockfile, unpinned Python requirements |
| Checkout safety | Stripe **live** key in source or client-exposed code, test key in source, network call without `try/catch`/`.catch` |
| Boundary error handling | missing `error.tsx` / `ErrorBoundary`, API routes without explicit handling |

**Score 0-30:** each category starts at 5; a `CRITICAL` zeroes it, each `HIGH` costs 2, each `MEDIUM` costs 1. Grade: `READY` 27+, `ALMOST` 20+, `RISKY` 12+, `NOT READY` below.

## Proof from this build

Auditing a real Next.js 16 project on this machine:

```
$ python3 vibeaudit_baran.py ../webstack --no-html
VibeAuditBaran 1.0.0 - production readiness
project: /Users/.../webstack
score: 23/30  ·  ALMOST

stubs      █████  5/5   0 finding(s)
env        ███░░  3/5   1 finding(s)
urls       ░░░░░  0/5   6 finding(s)
deps       █████  5/5   0 finding(s)
checkout   █████  5/5   0 finding(s)
errors     █████  5/5   0 finding(s)

TOP FIXES
  [HIGH] next.config.ts:5 env var BUILD_STANDALONE is used but missing from .env.example
```

The 6 URL findings are the `http://localhost:3000` fallbacks in `layout.tsx`, `robots.ts`, `sitemap.ts` and the email template - a real production risk if `NEXT_PUBLIC_APP_URL` is not set.

**17/17 unit tests pass** (`python3 -m unittest discover -s tests -v`): stub handler, mock data, env missing vs built-ins, no example, `.env` not ignored, localhost outside tests only, phantom dependency, unpinned spec and missing lock, requirements line numbers, client-exposed live key, fetch without catch, error boundary, ready-project score, category scoring, HTML rendering, CLI HTML+JSON and `--fail-under` exit code.

## What's in the ZIP

`vibeaudit_baran.py`, the `checks/` package (`stubs`, `env_check`, `deps_check`, `checkout_gate`), `report_template.html`, the 17-test suite, README and MIT LICENSE.

## Requirements

Python 3.8+ standard library only.

## Honest scope

- Static heuristics, not a runtime test: it finds patterns, it does not click your checkout.
- It reads source files only; `node_modules`, build output and lock contents are used selectively.
- The score is opinionated: read the findings, not only the number.
- The HTML report is a local file with inline JS for the severity filter - no external assets.

---

# العربية - VibeAuditBaran

**الكود يعمل… فلماذا لا يستطيع العميل الشراء؟** أمر واحد يفحص مشروع Next.js / React / Vite / Python عن الأعطال التي تظهر بعد الإطلاق رغم نجاح الاختبارات المحلية: معالجات وهمية، بيانات مزيفة، متغيرات بيئة غير موثقة، `localhost` مكتوب في الكود، حزم مختلقة غير موجودة في القفل، كود الدفع بلا معالجة أخطاء، ومفاتيح Stripe في المكان الخطأ.

- **ست فئات مُقيَّمة، 5 نقاط لكل واحدة (المجموع 30):** Stubs · Env · URLs المحلية · الاعتماديات · أمان الدفع · معالجة الأخطاء الحدّية.
- **الدرجة:** كل فئة تبدأ من 5؛ `CRITICAL` يصفّرها، و`HIGH` يخصم 2 و`MEDIUM` يخصم 1. التقدير: `READY` ‏27+ · `ALMOST` ‏20+ · `RISKY` ‏12+ · `NOT READY` أقل.
- **المخرجات:** بطاقة نقاط في Terminal وتقرير HTML محلي تفاعلي بأرقام الأسطر وجدول نتائج قابل للتصفية.
- **17/17 اختباراً ناجحاً** · Python 3.8+ والمكتبة المعيارية فقط · بلا شبكة وبلا حساب.
- **النطاق بصدق:** تحليل ساكن استدلالي وليس اختباراً فعلياً للدفع؛ والدرجة رأي قابل للمناقشة فاقرأ النتائج لا الرقم وحده.

---

**Support:** bug fixes free for one year - 📧 baranavisat@gmail.com · ☎️ / WhatsApp +90 531 326 37 22 · wa.me/905313263722
BTC: bc1q8dhtdrndxsl70e97t8grydfe6pjue37zrhzf6c · USDT-TRC20: TLWdTjqqogkXNEXGiPWsGdjFP6ioycxeWW

**License:** MIT © 2026 Baran Avisat - free to use, modify and redistribute with the copyright notice kept.

**Tags:** ai-coding, production-readiness, code-review, nextjs, react, security, stripe, env, static-analysis, python, cli
