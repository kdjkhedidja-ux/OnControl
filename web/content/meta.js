// Localized page titles and meta descriptions used by the client-side language switcher.
// Server-rendered metadata in app/*/page.jsx remains the English default for SEO; this file updates
// the active document title and description when the visitor changes language.

export const PAGE_META = {
  home: {
    en: { title: "OnControl — Real-time monitoring that fixes itself", description: "Monitor APIs, servers and pages around the clock. Email, Telegram, Slack and Discord alerts, and AI that repairs what breaks." },
    fr: { title: "OnControl — Une surveillance en temps réel qui se répare", description: "Surveillez vos API, serveurs et pages en continu. Alertes par e-mail, Telegram, Slack et Discord, et une IA qui répare ce qui casse." },
    ar: { title: "OnControl — مراقبة لحظية تصلح نفسها", description: "راقب واجهات API والخوادم والصفحات على مدار الساعة. تنبيهات عبر البريد وTelegram وSlack وDiscord، وذكاء اصطناعي يصلح ما يتعطل." },
  },
  product: {
    en: { title: "How OnControl works — Product", description: "Architecture, checks, incident grouping, AI diagnosis and safe automatic repair, explained." },
    fr: { title: "Comment fonctionne OnControl — Produit", description: "Architecture, tests, regroupement des incidents, diagnostic par l’IA et réparation automatique sûre, expliqués." },
    ar: { title: "كيف يعمل OnControl — المنتج", description: "البنية والفحوصات وتجميع الحوادث والتشخيص بالذكاء الاصطناعي والإصلاح التلقائي الآمن، مشروحة." },
  },
  pricing: {
    en: { title: "Pricing — OnControl", description: "Monitoring, real-browser checks, AI-recorded user journeys and AI repair. Free plan, then from 9 € a month." },
    fr: { title: "Tarifs — OnControl", description: "Surveillance, tests en vrai navigateur, parcours utilisateur enregistrés par l’IA et réparation par l’IA. Offre gratuite, puis à partir de 9 € par mois." },
    ar: { title: "الأسعار — OnControl", description: "مراقبة وفحوصات بمتصفح حقيقي ورحلات مستخدم يسجلها الذكاء الاصطناعي وإصلاح بالذكاء الاصطناعي. خطة مجانية ثم ابتداءً من 9 € شهرياً." },
  },
  features: {
    en: { title: "Features — OnControl", description: "Page, API, SSL, browser and server checks, grouped incidents, AI diagnosis, alerts and owner-approved repair." },
    fr: { title: "Fonctionnalités — OnControl", description: "Tests de page, d’API, SSL, navigateur et serveur, incidents regroupés, diagnostic par l’IA, alertes et réparation validée par le propriétaire." },
    ar: { title: "المزايا — OnControl", description: "فحوصات الصفحات وAPI وSSL والمتصفح والخادم، وحوادث مجمّعة، وتشخيص بالذكاء الاصطناعي، وتنبيهات، وإصلاح يوافق عليه المالك." },
  },
  about: {
    en: { title: "About — OnControl", description: "What OnControl is, the problem it addresses, its approach to monitoring and remediation, and its product vision." },
    fr: { title: "À propos — OnControl", description: "Ce qu’est OnControl, le problème qu’il traite, son approche de la surveillance et de la réparation, et sa vision produit." },
    ar: { title: "حول — OnControl", description: "ما هو OnControl، والمشكلة التي يعالجها، ونهجه في المراقبة والإصلاح، ورؤيته للمنتج." },
  },
  contact: {
    en: { title: "Contact — OnControl", description: "Contact OnControl support at support@oncontrol.app." },
    fr: { title: "Contact — OnControl", description: "Contactez le support OnControl à support@oncontrol.app." },
    ar: { title: "التواصل — OnControl", description: "تواصل مع دعم OnControl على support@oncontrol.app." },
  },
  docs: {
    en: { title: "Documentation — OnControl", description: "Start here: product documentation, agent installation and the OnControl security model." },
    fr: { title: "Documentation — OnControl", description: "Commencez ici : documentation produit, installation de l’agent et modèle de sécurité OnControl." },
    ar: { title: "الدليل — OnControl", description: "ابدأ من هنا: وثائق المنتج وتثبيت الوكيل ونموذج الأمان في OnControl." },
  },
  faq: {
    en: { title: "FAQ — OnControl", description: "Answers about monitoring, agent installation, AI repair, alerts, plans, data and support." },
    fr: { title: "FAQ — OnControl", description: "Réponses sur la surveillance, l’installation de l’agent, la réparation par l’IA, les alertes, les offres, les données et le support." },
    ar: { title: "الأسئلة الشائعة — OnControl", description: "إجابات حول المراقبة وتثبيت الوكيل والإصلاح بالذكاء الاصطناعي والتنبيهات والخطط والبيانات والدعم." },
  },
  terms: {
    en: { title: "Terms of use — OnControl", description: "The terms that govern use of OnControl." },
    fr: { title: "Conditions d’utilisation — OnControl", description: "Les conditions qui régissent l’utilisation d’OnControl." },
    ar: { title: "شروط الاستخدام — OnControl", description: "الشروط التي تحكم استخدام OnControl." },
  },
  privacy: {
    en: { title: "Privacy policy — OnControl", description: "How OnControl collects, stores and protects personal data." },
    fr: { title: "Politique de confidentialité — OnControl", description: "Comment OnControl collecte, stocke et protège les données personnelles." },
    ar: { title: "سياسة الخصوصية — OnControl", description: "كيف يجمع OnControl البيانات الشخصية ويخزّنها ويحميها." },
  },
  cookies: {
    en: { title: "Cookie policy — OnControl", description: "What OnControl stores in your browser and why." },
    fr: { title: "Politique de cookies — OnControl", description: "Ce qu’OnControl stocke dans votre navigateur et pourquoi." },
    ar: { title: "سياسة ملفات تعريف الارتباط — OnControl", description: "ما يخزّنه OnControl في متصفحك ولماذا." },
  },
  login: {
    en: { title: "Sign in — OnControl", description: "Sign in to OnControl or create an account." },
    fr: { title: "Connexion — OnControl", description: "Connectez-vous à OnControl ou créez un compte." },
    ar: { title: "تسجيل الدخول — OnControl", description: "سجّل الدخول إلى OnControl أو أنشئ حساباً." },
  },
  reset: {
    en: { title: "Reset password — OnControl", description: "Choose a new password for your OnControl account." },
    fr: { title: "Réinitialiser le mot de passe — OnControl", description: "Choisissez un nouveau mot de passe pour votre compte OnControl." },
    ar: { title: "إعادة تعيين كلمة المرور — OnControl", description: "اختر كلمة مرور جديدة لحسابك في OnControl." },
  },
  notFound: {
    en: { title: "Page not found — OnControl", description: "The page you requested could not be found." },
    fr: { title: "Page introuvable — OnControl", description: "La page demandée est introuvable." },
    ar: { title: "الصفحة غير موجودة — OnControl", description: "تعذّر العثور على الصفحة المطلوبة." },
  },
  demo: {
    en: { title: "Live demo — OnControl", description: "A real server monitored by OnControl right now: watch it break, alert and repair itself with AI. No sign-up." },
    fr: { title: "Démo en direct — OnControl", description: "Un vrai serveur surveillé par OnControl en ce moment : regardez-le tomber, alerter et se réparer avec l’IA. Sans inscription." },
    ar: { title: "عرض مباشر — OnControl", description: "خادم حقيقي يراقبه OnControl الآن: شاهد كيف يتعطل وينبّه ويُصلح نفسه بالذكاء الاصطناعي. دون تسجيل." },
  },
};
