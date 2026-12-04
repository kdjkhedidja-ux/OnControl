// Public page copy for /features, /about, /contact, /docs and /faq.
// Sources: content/product.js, content/legal.js, Plans.jsx, docs/installer-signing.md and the README.
// Keep the three languages in step. The English version prevails in case of difference.

export const FEATURES = {
  en: {
    eyebrow: "Features",
    title: "Everything OnControl watches, groups and repairs",
    lead: "OnControl combines external checks, a small server agent, real-browser testing, grouped incidents, AI diagnosis and owner-approved repairs in one place.",
    sections: [
      {
        id: "monitoring",
        title: "Monitoring from the outside",
        text: "Checks run from the OnControl cloud on a schedule. External checks start without installing anything, and no inbound port is opened on your server.",
        cards: [
          { title: "Page checks", body: "The page must answer with a success code, fast enough, and contain the expected text. Default interval: 5 minutes." },
          { title: "API checks", body: "An endpoint must return the expected status code (GET, POST…). Default interval: 1 to 5 minutes." },
          { title: "SSL checks", body: "Days left before the certificate expires. Checked every hour." },
          { title: "Browser checks", body: "A real Chromium browser loads the page every 15 minutes and reports Core Web Vitals, JavaScript errors and broken resources." },
          { title: "User journeys", body: "A visitor path is recorded once by the AI from a plain-language description, then replayed every 15 minutes. When a step fails, OnControl names it." },
        ],
      },
      {
        id: "server",
        title: "The server side",
        text: "An optional lightweight agent reports what is happening inside the server. It connects out to OnControl; no inbound port is opened.",
        cards: [
          { title: "Services and software", body: "Service status and installed software versions." },
          { title: "Resources", body: "CPU, memory and disk usage." },
          { title: "Heartbeat", body: "A heartbeat every 60 seconds keeps the server state current." },
        ],
      },
      {
        id: "incidents",
        title: "From failure to one alert",
        text: "A single broken database should not produce ten messages. OnControl waits briefly, finds the cause and sends one grouped alert.",
        cards: [
          { title: "Short grace period", body: "Outside failures wait 75 seconds so the agent can report what is really wrong." },
          { title: "Grouped by cause", body: "Symptoms such as “the site is down” are attached to the cause, such as a stopped MySQL service." },
          { title: "Plain-language diagnosis", body: "Claude explains the likely cause and the first thing to check, in two sentences." },
          { title: "One recovery message", body: "When the cause is fixed, symptoms are re-checked and one recovery message is sent." },
        ],
      },
      {
        id: "alerts",
        title: "Alerts where you work",
        text: "Alerts are sent in the language of your account.",
        cards: [
          { title: "Email", body: "Service and incident emails." },
          { title: "Telegram", body: "Alerts in a chat, with a one-tap approval button when a fix needs your decision." },
          { title: "Discord and Slack", body: "Alerts through the webhooks you configure." },
          { title: "Webhook", body: "Send the alert to your own endpoint." },
        ],
      },
      {
        id: "repair",
        title: "Repair under your control",
        text: "The AI never writes or runs commands of its own. It can only choose one action from the allowlist on your server, and you decide how much freedom it has.",
        cards: [
          { title: "Monitor", body: "Watch and alert. No action is executed." },
          { title: "Approve", body: "You confirm each action from Telegram or the dashboard. Unanswered requests expire." },
          { title: "Auto", body: "Allowed actions run immediately, within an hourly limit, and every action is logged." },
          { title: "Your allowlist", body: "The agent only accepts actions defined in /etc/oncontrol/actions.json, a file only root can change." },
        ],
      },
      {
        id: "status",
        title: "A status page for your visitors",
        text: "A public status page shows only the services you tick, under the names you choose, with their availability. Technical details are not published.",
      },
      {
        id: "security",
        title: "Security by design",
        text: "Precautions are built into the agent, the browser and the repair flow.",
        list: [
          "The agent makes outbound connections only; no inbound port is opened on your server.",
          "The agent runs as an unprivileged “oncontrol” user. Only allowlisted actions can run as root.",
          "The AI never writes commands; it can only pick an action name from your list, and your server checks it again before running it.",
          "An approved repair runs once. An approval that is not used within 15 minutes expires.",
          "The installer pins the agent version and checks its SHA-256 against a copy published on oncontrol.app, a separate system from the API.",
          "Each agent has its own key, stored only as a hash. Enrollment tokens work once.",
          "Private, internal and cloud-metadata addresses are blocked for every browser connection, including redirects, images and scripts.",
          "Passwords, tokens, API keys, card numbers and email addresses are masked before anything is sent to the AI.",
          "Journey values such as a test-account password are encrypted in a vault and never shown back in the dashboard.",
          "Journeys refuse to click final payment or order buttons. Use a test account and stop the journey at the checkout page.",
        ],
      },
    ],
    cta: { label: "See how it works", href: "/product" },
  },
  fr: {
    eyebrow: "Fonctionnalités",
    title: "Tout ce qu’OnControl surveille, regroupe et répare",
    lead: "OnControl réunit les tests externes, un petit agent serveur, les tests en vrai navigateur, le regroupement des incidents, le diagnostic par l’IA et les réparations validées par le propriétaire.",
    sections: [
      {
        id: "monitoring",
        title: "Surveillance depuis l’extérieur",
        text: "Les tests partent du cloud OnControl selon un calendrier. Les tests externes démarrent sans rien installer, et aucun port entrant n’est ouvert sur votre serveur.",
        cards: [
          { title: "Tests de page", body: "La page doit répondre avec un code de succès, assez vite, et contenir le texte attendu. Intervalle par défaut : 5 minutes." },
          { title: "Tests d’API", body: "Un endpoint doit renvoyer le code attendu (GET, POST…). Intervalle par défaut : 1 à 5 minutes." },
          { title: "Tests SSL", body: "Jours restants avant l’expiration du certificat. Vérifié toutes les heures." },
          { title: "Tests navigateur", body: "Un vrai navigateur Chromium charge la page toutes les 15 minutes et relève les Core Web Vitals, les erreurs JavaScript et les ressources cassées." },
          { title: "Parcours utilisateur", body: "Un parcours visiteur est enregistré une fois par l’IA à partir d’une description en langage clair, puis rejoué toutes les 15 minutes. En cas d’échec, OnControl nomme l’étape." },
        ],
      },
      {
        id: "server",
        title: "Le côté serveur",
        text: "Un agent léger facultatif remonte ce qui se passe dans le serveur. Il se connecte vers OnControl ; aucun port entrant n’est ouvert.",
        cards: [
          { title: "Services et logiciels", body: "État des services et versions des logiciels installés." },
          { title: "Ressources", body: "Utilisation du processeur, de la mémoire et du disque." },
          { title: "Battement", body: "Un battement toutes les 60 secondes garde l’état du serveur à jour." },
        ],
      },
      {
        id: "incidents",
        title: "De la panne à une seule alerte",
        text: "Une base de données en panne ne doit pas produire dix messages. OnControl attend un peu, trouve la cause et envoie une seule alerte groupée.",
        cards: [
          { title: "Courte attente", body: "Les pannes vues de l’extérieur attendent 75 secondes pour que l’agent révèle la vraie cause." },
          { title: "Regroupement par cause", body: "Les symptômes comme « le site est hors ligne » sont rattachés à la cause, par exemple un service MySQL arrêté." },
          { title: "Diagnostic clair", body: "Claude explique la cause probable et la première chose à vérifier, en deux phrases." },
          { title: "Un seul message de rétablissement", body: "Une fois la cause réglée, les symptômes sont revérifiés et un seul message de rétablissement est envoyé." },
        ],
      },
      {
        id: "alerts",
        title: "Des alertes là où vous travaillez",
        text: "Les alertes sont envoyées dans la langue de votre compte.",
        cards: [
          { title: "Email", body: "Emails de service et d’incident." },
          { title: "Telegram", body: "Alertes dans une discussion, avec un bouton d’approbation en un geste quand une réparation attend votre décision." },
          { title: "Discord et Slack", body: "Alertes via les webhooks que vous configurez." },
          { title: "Webhook", body: "Envoyez l’alerte vers votre propre endpoint." },
        ],
      },
      {
        id: "repair",
        title: "Réparation sous votre contrôle",
        text: "L’IA n’écrit ni n’exécute jamais ses propres commandes. Elle ne peut choisir qu’une action dans la liste autorisée sur votre serveur, et vous décidez de sa marge de manœuvre.",
        cards: [
          { title: "Surveiller", body: "Surveiller et alerter. Aucune action n’est exécutée." },
          { title: "Approuver", body: "Vous confirmez chaque action depuis Telegram ou le tableau de bord. Les demandes sans réponse expirent." },
          { title: "Auto", body: "Les actions autorisées s’exécutent immédiatement, dans une limite horaire, et chacune est journalisée." },
          { title: "Votre liste autorisée", body: "L’agent n’accepte que les actions définies dans /etc/oncontrol/actions.json, un fichier que seul root peut modifier." },
        ],
      },
      {
        id: "status",
        title: "Une page de statut pour vos visiteurs",
        text: "Une page de statut publique montre uniquement les services que vous cochez, sous les noms que vous choisissez, avec leur disponibilité. Les détails techniques ne sont pas publiés.",
      },
      {
        id: "security",
        title: "Sécurité dès la conception",
        text: "Des précautions sont intégrées à l’agent, au navigateur et au flux de réparation.",
        list: [
          "L’agent ne fait que des connexions sortantes ; aucun port entrant n’est ouvert sur votre serveur.",
          "L’agent tourne sous un utilisateur non privilégié « oncontrol ». Seules les actions autorisées peuvent s’exécuter en root.",
          "L’IA n’écrit jamais de commande ; elle ne peut que choisir un nom d’action dans votre liste, et votre serveur le revérifie avant de l’exécuter.",
          "Une réparation approuvée s’exécute une fois. Une approbation non utilisée dans les 15 minutes expire.",
          "L’installateur fixe la version de l’agent et vérifie son SHA-256 avec une copie publiée sur oncontrol.app, un système distinct de l’API.",
          "Chaque agent a sa propre clé, stockée uniquement sous forme d’empreinte. Les jetons d’inscription ne servent qu’une fois.",
          "Les adresses privées, internes et de métadonnées cloud sont bloquées pour chaque connexion du navigateur, y compris les redirections, images et scripts.",
          "Mots de passe, jetons, clés d’API, numéros de carte et adresses email sont masqués avant tout envoi à l’IA.",
          "Les valeurs de parcours comme le mot de passe d’un compte de test sont chiffrées dans un coffre et jamais réaffichées dans le tableau de bord.",
          "Les parcours refusent de cliquer sur les boutons finaux de paiement ou de commande. Utilisez un compte de test et arrêtez le parcours à la page de paiement.",
        ],
      },
    ],
    cta: { label: "Voir comment ça marche", href: "/product" },
  },
  ar: {
    eyebrow: "المزايا",
    title: "كل ما يراقبه OnControl ويجمعه ويصلحه",
    lead: "يجمع OnControl بين الفحوصات الخارجية ووكيل خادم صغير واختبارات المتصفح الحقيقي وتجميع الحوادث والتشخيص بالذكاء الاصطناعي والإصلاحات التي يوافق عليها المالك.",
    sections: [
      {
        id: "monitoring",
        title: "المراقبة من الخارج",
        text: "تنطلق الفحوصات من سحابة OnControl وفق جدول زمني. تبدأ الفحوصات الخارجية دون تثبيت أي شيء، ولا يُفتح أي منفذ وارد على خادمك.",
        cards: [
          { title: "فحص الصفحات", body: "يجب أن تستجيب الصفحة برمز نجاح وبسرعة كافية وأن تحتوي النص المتوقع. الفاصل الافتراضي: 5 دقائق." },
          { title: "فحص API", body: "يجب أن تُرجع نقطة النهاية رمز الحالة المتوقع (GET وPOST…). الفاصل الافتراضي: 1 إلى 5 دقائق." },
          { title: "فحص SSL", body: "الأيام المتبقية قبل انتهاء الشهادة. يُفحص كل ساعة." },
          { title: "فحص المتصفح", body: "يحمّل متصفح Chromium حقيقي الصفحة كل 15 دقيقة ويبلّغ عن Core Web Vitals وأخطاء JavaScript والملفات المعطوبة." },
          { title: "رحلات المستخدم", body: "يسجّل الذكاء الاصطناعي مسار الزائر مرة واحدة من وصف بلغة واضحة، ثم يُعاد كل 15 دقيقة. وعند فشل خطوة يحدد OnControl اسمها." },
        ],
      },
      {
        id: "server",
        title: "جانب الخادم",
        text: "وكيل خفيف اختياري يبلّغ عما يحدث داخل الخادم. يتصل خارجياً بـ OnControl؛ ولا يُفتح أي منفذ وارد.",
        cards: [
          { title: "الخدمات والبرمجيات", body: "حالة الخدمات وإصدارات البرمجيات المثبتة." },
          { title: "الموارد", body: "استهلاك المعالج والذاكرة والقرص." },
          { title: "النبضة", body: "نبضة كل 60 ثانية تُبقي حالة الخادم محدثة." },
        ],
      },
      {
        id: "incidents",
        title: "من العطل إلى تنبيه واحد",
        text: "تعطل قاعدة بيانات واحدة لا يجب أن ينتج عشرة رسائل. ينتظر OnControl قليلاً، ويجد السبب، ويرسل تنبيهاً واحداً مجمّعاً.",
        cards: [
          { title: "مهلة قصيرة", body: "تنتظر الأعطال الخارجية 75 ثانية حتى يبلّغ الوكيل بالسبب الحقيقي." },
          { title: "التجميع حسب السبب", body: "تُربط الأعراض مثل «الموقع متوقف» بالسبب، مثل توقف خدمة MySQL." },
          { title: "تشخيص بلغة واضحة", body: "يشرح Claude السبب المرجح وأول ما يجب فحصه في جملتين." },
          { title: "رسالة تعافٍ واحدة", body: "عند إصلاح السبب تُعاد فحوصات الأعراض وتُرسل رسالة تعافٍ واحدة." },
        ],
      },
      {
        id: "alerts",
        title: "تنبيهات حيث تعمل",
        text: "تُرسل التنبيهات بلغة حسابك.",
        cards: [
          { title: "البريد الإلكتروني", body: "رسائل الخدمة والحوادث." },
          { title: "Telegram", body: "تنبيهات في محادثة، مع زر موافقة بلمسة واحدة عندما يحتاج الإصلاح إلى قرارك." },
          { title: "Discord وSlack", body: "تنبيهات عبر webhooks التي تضبطها." },
          { title: "Webhook", body: "أرسل التنبيه إلى نقطة النهاية الخاصة بك." },
        ],
      },
      {
        id: "repair",
        title: "الإصلاح تحت سيطرتك",
        text: "لا يكتب الذكاء الاصطناعي أوامره ولا ينفذها أبداً. يمكنه فقط اختيار إجراء واحد من قائمة السماح على خادمك، وأنت تحدد مقدار حريته.",
        cards: [
          { title: "مراقبة", body: "راقب ونبّه. لا يُنفذ أي إجراء." },
          { title: "موافقة", body: "تؤكد كل إجراء من Telegram أو لوحة التحكم، وتنتهي الطلبات التي لا ترد عليها." },
          { title: "تلقائي", body: "تُنفذ الإجراءات المسموح بها فوراً ضمن حد ساعي، ويُسجَّل كل إجراء." },
          { title: "قائمة السماح", body: "لا يقبل الوكيل إلا الإجراءات المعرّفة في /etc/oncontrol/actions.json، وهو ملف لا يعدّله إلا root." },
        ],
      },
      {
        id: "status",
        title: "صفحة حالة لزوارك",
        text: "تعرض صفحة الحالة العامة الخدمات التي تختارها فقط، بالأسماء التي تحددها، مع توفرها. ولا تُنشر التفاصيل التقنية.",
      },
      {
        id: "security",
        title: "الأمان في صميم التصميم",
        text: "احتياطات مدمجة في الوكيل والمتصفح ومسار الإصلاح.",
        list: [
          "يجري الوكيل اتصالات صادرة فقط؛ ولا يُفتح أي منفذ وارد على خادمك.",
          "يعمل الوكيل بمستخدم محدود الصلاحيات اسمه ‎oncontrol‎. ولا تُنفَّذ بصلاحيات root إلا الإجراءات المسموح بها.",
          "لا يكتب الذكاء الاصطناعي أوامر أبداً؛ يختار فقط اسم إجراء من قائمتك، ويتحقق خادمك منه مرة أخرى قبل تنفيذه.",
          "الإصلاح الموافَق عليه يُنفَّذ مرة واحدة، والموافقة التي لا تُستعمل خلال 15 دقيقة تسقط.",
          "يثبّت المثبِّت إصدار الوكيل ويطابق بصمته SHA-256 مع نسخة منشورة على oncontrol.app، وهو نظام منفصل عن واجهة API.",
          "لكل وكيل مفتاحه الخاص المخزّن كبصمة فقط، ورموز التسجيل تُستعمل مرة واحدة.",
          "العناوين الخاصة والداخلية وعناوين بيانات السحابة محجوبة لكل اتصال يجريه المتصفح، بما فيه التحويلات والصور والسكربتات.",
          "تُخفى كلمات المرور والرموز ومفاتيح API وأرقام البطاقات وعناوين البريد قبل إرسال أي شيء إلى الذكاء الاصطناعي.",
          "قيم الرحلات مثل كلمة مرور حساب الاختبار تُحفظ مشفّرة في خزنة ولا تُعرض مجدداً في لوحة التحكم.",
          "ترفض الرحلات الضغط على أزرار الدفع أو تأكيد الطلب النهائية. استعمل حساب اختبار وأوقف الرحلة عند صفحة الدفع.",
        ],
      },
    ],
    cta: { label: "كيف يعمل", href: "/product" },
  },
};

export const ABOUT = {
  en: {
    eyebrow: "About",
    title: "Monitoring that acts, without taking control away from you",
    lead: "OnControl is a website and server monitoring service with AI-assisted diagnosis and remediation. It is built for teams that want fewer surprises and safer automation.",
    sections: [
      {
        id: "what",
        title: "What OnControl is",
        text: [
          "OnControl watches websites, APIs, pages, SSL certificates, browser journeys and connected servers. It checks them from the outside like a visitor and, with the optional agent, from the inside like an operator.",
          "When something fails, it groups the symptoms, explains the likely cause in plain words, alerts you in your language and, if you allow it, asks an AI model to choose a repair action that the agent runs on your server.",
        ],
      },
      {
        id: "problem",
        title: "The problem it addresses",
        text: "Most teams do not need another dashboard full of green dots. They need to know quickly that something is wrong, what is likely causing it, and what can be done safely.",
        list: [
          "Outages are often discovered by customers before the team sees them.",
          "One real failure can produce a storm of related alerts and hide the root cause.",
          "Dashboards show symptoms but rarely explain the first thing to check.",
          "Automation feels risky when it can run anything on a production server.",
        ],
      },
      {
        id: "approach",
        title: "Our approach",
        text: "OnControl is built around four ideas: observe from both sides, reduce noise, explain clearly and keep the owner in control.",
        cards: [
          { title: "Outside and inside", body: "External checks see what visitors see. The agent reports services, software versions and resource usage on the server." },
          { title: "One incident, one alert", body: "Related symptoms are grouped under a likely cause, so a single failure does not become ten messages." },
          { title: "Diagnosis in plain words", body: "Claude explains the probable cause and the first thing to check, in two sentences." },
          { title: "Owner-approved action", body: "The AI can only choose from the allowlist on your server. You choose Monitor, Approve or Auto, and every action is logged." },
        ],
      },
      {
        id: "vision",
        title: "Product vision",
        text: [
          "Our goal is a monitoring service that behaves like a careful operator: it notices problems early, explains them clearly, proposes a safe fix and records what happened, while the owner keeps the final say.",
          "We prefer conservative automation, explicit allowlists and data stored in the EU over broad access and silent actions. The product grows by making each of those steps more reliable, not by removing the owner from the loop.",
        ],
      },
      {
        id: "principles",
        title: "Principles",
        list: [
          "Owner control: no repair runs without the mode you chose and the allowlist you wrote.",
          "Least privilege: the agent runs as an unprivileged user and opens no inbound port.",
          "Clear limits: approvals expire, actions run once and Auto mode has an hourly limit.",
          "Privacy: sensitive values are masked before AI processing, and journey values are encrypted.",
          "Transparency: the action history and the public policies are available to you.",
        ],
      },
    ],
    cta: { label: "Read how it works", href: "/product" },
  },
  fr: {
    eyebrow: "À propos",
    title: "Une surveillance qui agit, sans vous retirer le contrôle",
    lead: "OnControl est un service de surveillance de sites et de serveurs avec diagnostic et réparation assistés par l’IA. Il est conçu pour les équipes qui veulent moins de surprises et une automatisation plus sûre.",
    sections: [
      {
        id: "what",
        title: "Ce qu’est OnControl",
        text: [
          "OnControl surveille les sites, API, pages, certificats SSL, parcours navigateur et serveurs connectés. Il les vérifie de l’extérieur comme un visiteur et, avec l’agent facultatif, de l’intérieur comme un opérateur.",
          "Quand quelque chose casse, il regroupe les symptômes, explique la cause probable en langage clair, vous alerte dans votre langue et, si vous l’autorisez, demande à un modèle d’IA de choisir une action de réparation que l’agent exécute sur votre serveur.",
        ],
      },
      {
        id: "problem",
        title: "Le problème traité",
        text: "La plupart des équipes n’ont pas besoin d’un tableau de bord de plus rempli de points verts. Elles doivent savoir vite que quelque chose ne va pas, ce qui en est probablement la cause et ce qui peut être fait sans risque.",
        list: [
          "Les pannes sont souvent découvertes par les clients avant l’équipe.",
          "Une vraie panne peut produire une avalanche d’alertes liées et masquer la cause racine.",
          "Les tableaux de bord montrent les symptômes mais expliquent rarement la première chose à vérifier.",
          "L’automatisation paraît risquée quand elle peut tout exécuter sur un serveur de production.",
        ],
      },
      {
        id: "approach",
        title: "Notre approche",
        text: "OnControl repose sur quatre idées : observer des deux côtés, réduire le bruit, expliquer clairement et laisser le contrôle au propriétaire.",
        cards: [
          { title: "Dehors et dedans", body: "Les tests externes voient ce que voient les visiteurs. L’agent remonte les services, les versions des logiciels et l’usage des ressources du serveur." },
          { title: "Un incident, une alerte", body: "Les symptômes liés sont regroupés sous une cause probable, pour qu’une seule panne ne devienne pas dix messages." },
          { title: "Un diagnostic en mots simples", body: "Claude explique la cause probable et la première chose à vérifier, en deux phrases." },
          { title: "Une action validée par le propriétaire", body: "L’IA ne peut choisir que dans la liste autorisée de votre serveur. Vous choisissez Surveiller, Approuver ou Auto, et chaque action est journalisée." },
        ],
      },
      {
        id: "vision",
        title: "Vision du produit",
        text: [
          "Notre objectif est un service de surveillance qui se comporte comme un opérateur prudent : il remarque tôt les problèmes, les explique clairement, propose une réparation sûre et consigne ce qui s’est passé, tandis que le propriétaire garde le dernier mot.",
          "Nous préférons une automatisation prudente, des listes autorisées explicites et des données stockées dans l’UE à un accès large et à des actions silencieuses. Le produit progresse en rendant chacune de ces étapes plus fiable, pas en retirant le propriétaire de la boucle.",
        ],
      },
      {
        id: "principles",
        title: "Principes",
        list: [
          "Contrôle du propriétaire : aucune réparation ne s’exécute sans le mode choisi et la liste autorisée que vous avez écrite.",
          "Moindre privilège : l’agent tourne sous un utilisateur non privilégié et n’ouvre aucun port entrant.",
          "Limites claires : les approbations expirent, les actions s’exécutent une fois et le mode Auto a une limite horaire.",
          "Confidentialité : les valeurs sensibles sont masquées avant le traitement par l’IA, et les valeurs de parcours sont chiffrées.",
          "Transparence : l’historique des actions et les politiques publiques sont à votre disposition.",
        ],
      },
    ],
    cta: { label: "Lire le fonctionnement", href: "/product" },
  },
  ar: {
    eyebrow: "حول",
    title: "مراقبة تتصرف، دون انتزاع السيطرة منك",
    lead: "OnControl خدمة لمراقبة المواقع والخوادم مع تشخيص وإصلاح بمساعدة الذكاء الاصطناعي. صُممت للفرق التي تريد مفاجآت أقل وأتمتة أكثر أماناً.",
    sections: [
      {
        id: "what",
        title: "ما هو OnControl",
        text: [
          "يراقب OnControl المواقع وواجهات API والصفحات وشهادات SSL ورحلات المتصفح والخوادم المرتبطة. يفحصها من الخارج كما يفعل الزائر، ومع الوكيل الاختياري من الداخل كما يفعل المشغّل.",
          "عند حدوث عطل يجمع الأعراض، ويشرح السبب المرجح بلغة واضحة، وينبهك بلغتك، وإذا سمحت بذلك يطلب من نموذج ذكاء اصطناعي اختيار إجراء إصلاح ينفذه الوكيل على خادمك.",
        ],
      },
      {
        id: "problem",
        title: "المشكلة التي يعالجها",
        text: "معظم الفرق لا تحتاج لوحة تحكم أخرى مليئة بالنقاط الخضراء. تحتاج أن تعرف بسرعة أن هناك مشكلة، وما السبب المرجح، وما الذي يمكن فعله بأمان.",
        list: [
          "غالباً ما يكتشف العملاء الأعطال قبل الفريق.",
          "قد يُنتج عطل واحد سيلاً من التنبيهات المرتبطة ويخفي السبب الجذري.",
          "تعرض لوحات التحكم الأعراض لكنها نادراً ما تشرح أول ما يجب فحصه.",
          "تبدو الأتمتة محفوفة بالمخاطر عندما تستطيع تنفيذ أي شيء على خادم الإنتاج.",
        ],
      },
      {
        id: "approach",
        title: "نهجنا",
        text: "يقوم OnControl على أربع أفكار: المراقبة من الجانبين، وتقليل الضجيج، والشرح الواضح، وإبقاء السيطرة بيد المالك.",
        cards: [
          { title: "من الخارج ومن الداخل", body: "ترى الفحوصات الخارجية ما يراه الزوار. ويبلّغ الوكيل عن الخدمات وإصدارات البرمجيات واستهلاك الموارد على الخادم." },
          { title: "حادثة واحدة، تنبيه واحد", body: "تُجمع الأعراض المرتبطة تحت سبب مرجح، حتى لا يتحول عطل واحد إلى عشر رسائل." },
          { title: "تشخيص بكلمات واضحة", body: "يشرح Claude السبب المحتمل وأول ما يجب فحصه في جملتين." },
          { title: "إجراء يوافق عليه المالك", body: "لا يمكن للذكاء الاصطناعي الاختيار إلا من قائمة السماح على خادمك. وأنت تختار مراقبة أو موافقة أو تلقائي، ويُسجَّل كل إجراء." },
        ],
      },
      {
        id: "vision",
        title: "رؤية المنتج",
        text: [
          "هدفنا خدمة مراقبة تتصرف كمشغّل حذر: تلاحظ المشكلات مبكراً، وتشرحها بوضوح، وتقترح إصلاحاً آمناً، وتسجّل ما حدث، بينما يبقى القرار النهائي للمالك.",
          "نفضّل الأتمتة الحذرة وقوائم السماح الصريحة والبيانات المخزنة في الاتحاد الأوروبي على الوصول الواسع والإجراءات الصامتة. وينمو المنتج بجعل كل خطوة من هذه الخطوات أكثر موثوقية، لا بإبعاد المالك عن الحلقة.",
        ],
      },
      {
        id: "principles",
        title: "المبادئ",
        list: [
          "سيطرة المالك: لا يُنفذ أي إصلاح دون الوضع الذي اخترته وقائمة السماح التي كتبتها.",
          "أقل صلاحية: يعمل الوكيل بمستخدم محدود الصلاحيات ولا يفتح أي منفذ وارد.",
          "حدود واضحة: تنتهي الموافقات، ويُنفذ الإجراء مرة واحدة، وللوضع التلقائي حد ساعي.",
          "الخصوصية: تُخفى القيم الحساسة قبل معالجة الذكاء الاصطناعي، وتُشفَّر قيم الرحلات.",
          "الشفافية: سجل الإجراءات والسياسات العامة متاحة لك.",
        ],
      },
    ],
    cta: { label: "اقرأ كيف يعمل", href: "/product" },
  },
};

export const CONTACT = {
  en: {
    eyebrow: "Contact",
    title: "Talk to OnControl",
    lead: "The official support address is support@oncontrol.app.",
    email: {
      label: "Email support",
      address: "support@oncontrol.app",
      note: "Product questions, account help, security reports, privacy requests and legal questions all go to this address.",
    },
    sections: [
      {
        id: "help",
        title: "What to include",
        text: "To help us understand the issue quickly, include:",
        list: [
          "The email address of your OnControl account.",
          "The site or server URL concerned.",
          "What you expected and what happened.",
          "The time of the incident and any alert you received.",
          "A screenshot if it helps explain the problem.",
        ],
        note: "Never send passwords, API keys or other secrets by email.",
      },
      {
        id: "self-service",
        title: "Changes you can make yourself",
        text: "Most account, site, alert-channel and plan changes can be made from the dashboard. Account deletion is also available there.",
        links: [
          { label: "Sign in to the dashboard", href: "/login", desc: "Manage your sites, checks, alerts and plan." },
          { label: "Plans and pricing", href: "/pricing", desc: "See the current plans and limits." },
        ],
      },
      {
        id: "legal",
        title: "Legal and privacy",
        text: "The operator details and the legal basis for processing are in the Terms of use and the Privacy policy.",
        links: [
          { label: "Terms of use", href: "/terms", desc: "Service terms, fees and liability." },
          { label: "Privacy policy", href: "/privacy", desc: "Data collected, storage and your rights." },
          { label: "Cookie policy", href: "/cookies", desc: "What is stored in your browser." },
        ],
      },
    ],
    cta: { label: "Email support", href: "mailto:support@oncontrol.app" },
  },
  fr: {
    eyebrow: "Contact",
    title: "Parler à OnControl",
    lead: "L’adresse de support officielle est support@oncontrol.app.",
    email: {
      label: "Support par email",
      address: "support@oncontrol.app",
      note: "Les questions produit, l’aide sur le compte, les signalements de sécurité, les demandes de confidentialité et les questions juridiques passent toutes par cette adresse.",
    },
    sections: [
      {
        id: "help",
        title: "Ce qu’il faut indiquer",
        text: "Pour nous aider à comprendre rapidement le problème, indiquez :",
        list: [
          "L’adresse email de votre compte OnControl.",
          "L’URL du site ou du serveur concerné.",
          "Ce que vous attendiez et ce qui s’est passé.",
          "L’heure de l’incident et toute alerte reçue.",
          "Une capture d’écran si elle aide à expliquer le problème.",
        ],
        note: "N’envoyez jamais de mots de passe, de clés d’API ou d’autres secrets par email.",
      },
      {
        id: "self-service",
        title: "Les changements que vous pouvez faire vous-même",
        text: "La plupart des changements de compte, de site, de canal d’alerte et d’offre se font depuis le tableau de bord. La suppression du compte y est également disponible.",
        links: [
          { label: "Se connecter au tableau de bord", href: "/login", desc: "Gérer vos sites, tests, alertes et offre." },
          { label: "Offres et tarifs", href: "/pricing", desc: "Voir les offres et limites actuelles." },
        ],
      },
      {
        id: "legal",
        title: "Juridique et confidentialité",
        text: "Les coordonnées de l’exploitant et la base légale du traitement figurent dans les Conditions d’utilisation et la Politique de confidentialité.",
        links: [
          { label: "Conditions d’utilisation", href: "/terms", desc: "Conditions du service, tarifs et responsabilité." },
          { label: "Politique de confidentialité", href: "/privacy", desc: "Données collectées, stockage et vos droits." },
          { label: "Politique de cookies", href: "/cookies", desc: "Ce qui est stocké dans votre navigateur." },
        ],
      },
    ],
    cta: { label: "Écrire au support", href: "mailto:support@oncontrol.app" },
  },
  ar: {
    eyebrow: "التواصل",
    title: "تحدث إلى OnControl",
    lead: "عنوان الدعم الرسمي هو support@oncontrol.app.",
    email: {
      label: "الدعم بالبريد الإلكتروني",
      address: "support@oncontrol.app",
      note: "أسئلة المنتج ومساعدة الحساب وبلاغات الأمان وطلبات الخصوصية والأسئلة القانونية كلها تُرسل إلى هذا العنوان.",
    },
    sections: [
      {
        id: "help",
        title: "ما الذي يجب تضمينه",
        text: "لمساعدتنا على فهم المشكلة بسرعة، أضمّن:",
        list: [
          "عنوان البريد الإلكتروني لحسابك في OnControl.",
          "رابط الموقع أو الخادم المعني.",
          "ما كنت تتوقعه وما حدث فعلاً.",
          "وقت الحادثة وأي تنبيه تلقيته.",
          "لقطة شاشة إن كانت تساعد في توضيح المشكلة.",
        ],
        note: "لا ترسل أبداً كلمات المرور أو مفاتيح API أو أي أسرار بالبريد الإلكتروني.",
      },
      {
        id: "self-service",
        title: "تغييرات يمكنك إجراؤها بنفسك",
        text: "يمكن إجراء معظم تغييرات الحساب والموقع وقناة التنبيه والخطة من لوحة التحكم. وحذف الحساب متاح هناك أيضاً.",
        links: [
          { label: "الدخول إلى لوحة التحكم", href: "/login", desc: "إدارة مواقعك وفحوصاتك وتنبيهاتك وخطتك." },
          { label: "الخطط والأسعار", href: "/pricing", desc: "اطّلع على الخطط والحدود الحالية." },
        ],
      },
      {
        id: "legal",
        title: "القانون والخصوصية",
        text: "بيانات المشغّل والأساس القانوني للمعالجة موجودة في شروط الاستخدام وسياسة الخصوصية.",
        links: [
          { label: "شروط الاستخدام", href: "/terms", desc: "شروط الخدمة والرسوم والمسؤولية." },
          { label: "سياسة الخصوصية", href: "/privacy", desc: "البيانات المجمّعة والتخزين وحقوقك." },
          { label: "سياسة ملفات تعريف الارتباط", href: "/cookies", desc: "ما يُخزَّن في متصفحك." },
        ],
      },
    ],
    cta: { label: "راسل الدعم", href: "mailto:support@oncontrol.app" },
  },
};

export const DOCS = {
  en: {
    eyebrow: "Documentation",
    title: "Start here",
    lead: "A starting point for understanding OnControl, connecting a server and reviewing the security model. Detailed API and agent reference documentation is not yet published; this page identifies what is available today.",
    sections: [
      {
        id: "product",
        title: "Understand the product",
        text: "The product page explains the architecture, the checks, incident grouping, AI diagnosis and repair modes.",
        links: [
          { label: "Architecture", href: "/product#architecture", desc: "What runs where and how data flows." },
          { label: "Checks", href: "/product#checks", desc: "Page, API, SSL, browser, journey and server checks." },
          { label: "Incidents", href: "/product#incidents", desc: "How failures become one grouped alert." },
          { label: "Automatic repair", href: "/product#repair", desc: "Allowlist, Monitor, Approve and Auto modes." },
          { label: "Security by design", href: "/product#security", desc: "Agent permissions, installer verification and data handling." },
        ],
      },
      {
        id: "agent",
        title: "Install the server agent",
        text: [
          "The agent is optional. Page, API, SSL and browser checks start without it. Install it to monitor services and resources and to enable repairs.",
          "Copy the one-line command from your dashboard and run it on the server as your normal user, not with sudo. The bootstrap verifies the installer’s signature before asking for sudo.",
        ],
        code: "curl -fsSL https://oncontrol.app/bootstrap.sh | bash -s <TOKEN>",
        note: "The installer verifies the agent’s SHA-256 against a copy published on oncontrol.app. Enrollment tokens work once and expire in 1 hour.",
      },
      {
        id: "security",
        title: "Security model",
        text: "The short version:",
        list: [
          "The agent connects out to OnControl and opens no inbound port on your server.",
          "It runs as an unprivileged “oncontrol” user. Only actions in /etc/oncontrol/actions.json can run as root, and only root can change that file.",
          "The AI never writes commands. It picks an action name, and your server checks it again before running it.",
          "Approvals expire and each approved repair runs once.",
          "The bootstrap verifies the installer’s signature, and the installer verifies the agent’s checksum against a copy published on this website.",
          "Private, internal and cloud-metadata addresses are blocked for every browser connection.",
          "Sensitive values are masked before AI processing, and journey values are encrypted in a vault.",
        ],
      },
      {
        id: "reference",
        title: "What is documented today",
        text: [
          "This website documents the product at a high level, the public policies and the support address. The API, scheduler and agent source code are not published as public reference documentation.",
          "For a specific behaviour, use the product page first, then contact support at support@oncontrol.app if the answer is not there.",
        ],
        links: [
          { label: "Product documentation", href: "/product", desc: "Architecture, checks, incidents, repair and security." },
          { label: "Features", href: "/features", desc: "The capabilities in one place." },
          { label: "FAQ", href: "/faq", desc: "Short answers about the product." },
          { label: "Security and legal", href: "/privacy", desc: "Data handling, providers and your rights." },
        ],
      },
    ],
    cta: { label: "Read the product page", href: "/product" },
  },
  fr: {
    eyebrow: "Documentation",
    title: "Commencer ici",
    lead: "Un point de départ pour comprendre OnControl, connecter un serveur et examiner le modèle de sécurité. Une documentation de référence détaillée de l’API et de l’agent n’est pas encore publiée ; cette page indique ce qui est disponible aujourd’hui.",
    sections: [
      {
        id: "product",
        title: "Comprendre le produit",
        text: "La page produit explique l’architecture, les tests, le regroupement des incidents, le diagnostic par l’IA et les modes de réparation.",
        links: [
          { label: "Architecture", href: "/product#architecture", desc: "Ce qui tourne où et comment circulent les données." },
          { label: "Tests", href: "/product#checks", desc: "Tests de page, API, SSL, navigateur, parcours et serveur." },
          { label: "Incidents", href: "/product#incidents", desc: "Comment les pannes deviennent une seule alerte groupée." },
          { label: "Réparation automatique", href: "/product#repair", desc: "Liste autorisée et modes Surveiller, Approuver et Auto." },
          { label: "Sécurité dès la conception", href: "/product#security", desc: "Permissions de l’agent, vérification de l’installateur et traitement des données." },
        ],
      },
      {
        id: "agent",
        title: "Installer l’agent serveur",
        text: [
          "L’agent est facultatif. Les tests de page, d’API, SSL et navigateur démarrent sans lui. Installez-le pour surveiller les services et les ressources et pour activer les réparations.",
          "Copiez la commande d’une ligne depuis votre tableau de bord et lancez-la sur le serveur avec votre utilisateur normal, sans sudo. Le bootstrap vérifie la signature de l’installateur avant de demander sudo.",
        ],
        code: "curl -fsSL https://oncontrol.app/bootstrap.sh | bash -s <TOKEN>",
        note: "L’installateur vérifie le SHA-256 de l’agent avec une copie publiée sur oncontrol.app. Les jetons d’inscription ne servent qu’une fois et expirent au bout d’une heure.",
      },
      {
        id: "security",
        title: "Modèle de sécurité",
        text: "En bref :",
        list: [
          "L’agent se connecte vers OnControl et n’ouvre aucun port entrant sur votre serveur.",
          "Il tourne sous un utilisateur non privilégié « oncontrol ». Seules les actions de /etc/oncontrol/actions.json peuvent s’exécuter en root, et seul root peut modifier ce fichier.",
          "L’IA n’écrit jamais de commande. Elle choisit un nom d’action, et votre serveur le revérifie avant de l’exécuter.",
          "Les approbations expirent et chaque réparation approuvée s’exécute une fois.",
          "Le bootstrap vérifie la signature de l’installateur, et l’installateur vérifie l’empreinte de l’agent avec une copie publiée sur ce site.",
          "Les adresses privées, internes et de métadonnées cloud sont bloquées pour chaque connexion du navigateur.",
          "Les valeurs sensibles sont masquées avant le traitement par l’IA, et les valeurs de parcours sont chiffrées dans un coffre.",
        ],
      },
      {
        id: "reference",
        title: "Ce qui est documenté aujourd’hui",
        text: [
          "Ce site documente le produit à un niveau général, les politiques publiques et l’adresse de support. Le code de l’API, du planificateur et de l’agent n’est pas publié comme documentation de référence publique.",
          "Pour un comportement précis, consultez d’abord la page produit, puis écrivez à support@oncontrol.app si la réponse ne s’y trouve pas.",
        ],
        links: [
          { label: "Documentation produit", href: "/product", desc: "Architecture, tests, incidents, réparation et sécurité." },
          { label: "Fonctionnalités", href: "/features", desc: "Les capacités réunies au même endroit." },
          { label: "FAQ", href: "/faq", desc: "Réponses courtes sur le produit." },
          { label: "Sécurité et juridique", href: "/privacy", desc: "Traitement des données, prestataires et vos droits." },
        ],
      },
    ],
    cta: { label: "Lire la page produit", href: "/product" },
  },
  ar: {
    eyebrow: "الدليل",
    title: "ابدأ من هنا",
    lead: "نقطة بداية لفهم OnControl وربط خادم ومراجعة نموذج الأمان. لم تُنشر بعد وثائق مرجعية مفصلة لواجهة API والوكيل؛ وتوضح هذه الصفحة ما هو متاح اليوم.",
    sections: [
      {
        id: "product",
        title: "افهم المنتج",
        text: "تشرح صفحة المنتج البنية والفحوصات وتجميع الحوادث والتشخيص بالذكاء الاصطناعي وأوضاع الإصلاح.",
        links: [
          { label: "البنية", href: "/product#architecture", desc: "ما يعمل وأين وكيف تتدفق البيانات." },
          { label: "الفحوصات", href: "/product#checks", desc: "فحوصات الصفحة وAPI وSSL والمتصفح والرحلات والخادم." },
          { label: "الحوادث", href: "/product#incidents", desc: "كيف تتحول الأعطال إلى تنبيه واحد مجمّع." },
          { label: "الإصلاح التلقائي", href: "/product#repair", desc: "قائمة السماح وأوضاع مراقبة وموافقة وتلقائي." },
          { label: "الأمان في صميم التصميم", href: "/product#security", desc: "صلاحيات الوكيل والتحقق من المثبِّت ومعالجة البيانات." },
        ],
      },
      {
        id: "agent",
        title: "ثبّت وكيل الخادم",
        text: [
          "الوكيل اختياري. تبدأ فحوصات الصفحة وAPI وSSL والمتصفح دونه. ثبّته لمراقبة الخدمات والموارد ولتفعيل الإصلاحات.",
          "انسخ الأمر من لوحة التحكم وشغّله على الخادم بمستخدمك العادي، لا بـ sudo. يتحقق bootstrap من توقيع المثبِّت قبل طلب sudo.",
        ],
        code: "curl -fsSL https://oncontrol.app/bootstrap.sh | bash -s <TOKEN>",
        note: "يتحقق المثبِّت من بصمة SHA-256 للوكيل مقابل نسخة منشورة على oncontrol.app. ورموز التسجيل تُستعمل مرة واحدة وتنتهي خلال ساعة.",
      },
      {
        id: "security",
        title: "نموذج الأمان",
        text: "باختصار:",
        list: [
          "يتصل الوكيل خارجياً بـ OnControl ولا يفتح أي منفذ وارد على خادمك.",
          "يعمل بمستخدم محدود الصلاحيات اسمه ‎oncontrol‎. ولا تُنفَّذ بصلاحيات root إلا إجراءات /etc/oncontrol/actions.json، ولا يعدّل ذلك الملف إلا root.",
          "لا يكتب الذكاء الاصطناعي أوامر أبداً. يختار اسم إجراء، ويتحقق خادمك منه مرة أخرى قبل تنفيذه.",
          "تنتهي الموافقات، ويُنفَّذ كل إصلاح موافَق عليه مرة واحدة.",
          "يتحقق bootstrap من توقيع المثبِّت، ويتحقق المثبِّت من بصمة الوكيل مقابل نسخة منشورة على هذا الموقع.",
          "العناوين الخاصة والداخلية وعناوين بيانات السحابة محجوبة لكل اتصال يجريه المتصفح.",
          "تُخفى القيم الحساسة قبل معالجة الذكاء الاصطناعي، وتُشفَّر قيم الرحلات في خزنة.",
        ],
      },
      {
        id: "reference",
        title: "ما هو موثّق اليوم",
        text: [
          "يوثّق هذا الموقع المنتج على مستوى عام، والسياسات العامة، وعنوان الدعم. ولا يُنشر كود API والمجدول والوكيل كوثائق مرجعية عامة.",
          "لسلوك محدد، ابدأ بصفحة المنتج، ثم راسل support@oncontrol.app إذا لم تجد الإجابة.",
        ],
        links: [
          { label: "وثائق المنتج", href: "/product", desc: "البنية والفحوصات والحوادث والإصلاح والأمان." },
          { label: "المزايا", href: "/features", desc: "القدرات في مكان واحد." },
          { label: "الأسئلة الشائعة", href: "/faq", desc: "إجابات قصيرة عن المنتج." },
          { label: "الأمان والقانون", href: "/privacy", desc: "معالجة البيانات والمزوّدون وحقوقك." },
        ],
      },
    ],
    cta: { label: "اقرأ صفحة المنتج", href: "/product" },
  },
};

export const FAQ = {
  en: {
    eyebrow: "FAQ",
    title: "Questions, answered",
    lead: "Short answers based on the product behaviour, pricing, terms and privacy policy on this site.",
    sections: [
      {
        id: "monitoring",
        title: "Monitoring",
        faqs: [
          { q: "What can OnControl monitor?", a: "Pages, APIs, SSL certificates, real-browser performance, user journeys and, with the optional agent, server services and resources." },
          { q: "Do I need to install an agent?", a: "No for external page, API, SSL and browser checks. The agent is needed to monitor server services and resources and to enable repairs." },
          { q: "How often do checks run?", a: "Defaults are 5 minutes for pages, 1 to 5 minutes for APIs, hourly for SSL, 15 minutes for browser checks and journeys, and 60 seconds for agent heartbeats. Your plan can set the minimum interval." },
          { q: "What happens when a check fails?", a: "OnControl waits 75 seconds for outside failures, looks for the cause, groups related symptoms and sends one alert with a plain-language diagnosis." },
        ],
      },
      {
        id: "repair-security",
        title: "Repair and security",
        faqs: [
          { q: "Does the AI run commands on my server?", a: "No. It can only choose an action name from the allowlist in /etc/oncontrol/actions.json. The agent checks the action again before running it." },
          { q: "What repair modes exist?", a: "Monitor (alerts only), Approve (you confirm each action) and Auto (allowed actions run within an hourly limit, with an audit log)." },
          { q: "Can someone access my server through OnControl?", a: "The agent makes outbound connections only and opens no inbound port. It runs as an unprivileged user and can only run the allowlisted actions as root." },
          { q: "Which alert channels are supported?", a: "Email, Telegram, Discord, Slack and generic webhooks. Alerts use the language of your account." },
          { q: "Is my data sent to an AI provider?", a: "For diagnosis, repair choice and journey recording, relevant check results and error messages are sent to Anthropic’s Claude API. Passwords, tokens, API keys, card numbers and email addresses are masked first. Journey values are not sent. See the Privacy policy." },
        ],
      },
      {
        id: "plans-data",
        title: "Plans, data and support",
        faqs: [
          { q: "Is there a free plan?", a: "Yes. The Pricing page lists the current plans, limits and prices." },
          { q: "How do billing and cancellation work?", a: "Paid plans are billed monthly or yearly through Stripe, VAT included. You can cancel at any time; the plan stays active until the end of the paid period. Refunds follow the legal period described in the Terms of use." },
          { q: "Where is my data stored?", a: "Account and monitoring data are stored with providers in the EU (Frankfurt and the Netherlands). Some processors operate outside the EU; the Privacy policy lists them and the safeguards used." },
          { q: "Can visitors see my status page?", a: "Yes, if you enable it. It shows only the services you select, under the names you choose, with availability. Error messages, check URLs, server details and AI diagnoses are not published." },
          { q: "Does OnControl guarantee uptime?", a: "No. OnControl is a monitoring and alerting safety net, not a replacement for your own operations. The Terms of use describe availability and liability." },
          { q: "How do I get help?", a: "Write to support@oncontrol.app. The Contact page explains what to include." },
        ],
      },
    ],
    cta: { label: "Contact support", href: "/contact" },
  },
  fr: {
    eyebrow: "FAQ",
    title: "Questions fréquentes",
    lead: "Des réponses courtes fondées sur le comportement du produit, les tarifs, les conditions et la politique de confidentialité de ce site.",
    sections: [
      {
        id: "monitoring",
        title: "Surveillance",
        faqs: [
          { q: "Que peut surveiller OnControl ?", a: "Les pages, API, certificats SSL, performances en vrai navigateur, parcours utilisateur et, avec l’agent facultatif, les services et ressources du serveur." },
          { q: "Dois-je installer un agent ?", a: "Non pour les tests externes de page, d’API, SSL et navigateur. L’agent est nécessaire pour surveiller les services et ressources du serveur et pour activer les réparations." },
          { q: "À quelle fréquence les tests tournent-ils ?", a: "Par défaut : 5 minutes pour les pages, 1 à 5 minutes pour les API, une heure pour SSL, 15 minutes pour les tests navigateur et parcours, et 60 secondes pour le battement de l’agent. Votre offre peut fixer l’intervalle minimal." },
          { q: "Que se passe-t-il quand un test échoue ?", a: "OnControl attend 75 secondes pour les pannes externes, cherche la cause, regroupe les symptômes liés et envoie une seule alerte avec un diagnostic en langage clair." },
        ],
      },
      {
        id: "repair-security",
        title: "Réparation et sécurité",
        faqs: [
          { q: "L’IA exécute-t-elle des commandes sur mon serveur ?", a: "Non. Elle ne peut choisir qu’un nom d’action dans la liste autorisée de /etc/oncontrol/actions.json. L’agent revérifie l’action avant de l’exécuter." },
          { q: "Quels modes de réparation existent ?", a: "Surveiller (alertes uniquement), Approuver (vous confirmez chaque action) et Auto (les actions autorisées s’exécutent dans une limite horaire, avec un journal d’audit)." },
          { q: "Quelqu’un peut-il accéder à mon serveur via OnControl ?", a: "L’agent ne fait que des connexions sortantes et n’ouvre aucun port entrant. Il tourne sous un utilisateur non privilégié et ne peut exécuter en root que les actions autorisées." },
          { q: "Quels canaux d’alerte sont pris en charge ?", a: "Email, Telegram, Discord, Slack et webhooks génériques. Les alertes utilisent la langue de votre compte." },
          { q: "Mes données sont-elles envoyées à un fournisseur d’IA ?", a: "Pour le diagnostic, le choix de réparation et l’enregistrement des parcours, les résultats de tests et messages d’erreur pertinents sont envoyés à l’API Claude d’Anthropic. Les mots de passe, jetons, clés d’API, numéros de carte et adresses email sont d’abord masqués. Les valeurs de parcours ne sont pas envoyées. Voir la Politique de confidentialité." },
        ],
      },
      {
        id: "plans-data",
        title: "Offres, données et support",
        faqs: [
          { q: "Existe-t-il une offre gratuite ?", a: "Oui. La page Tarifs présente les offres, limites et prix actuels." },
          { q: "Comment fonctionnent la facturation et la résiliation ?", a: "Les offres payantes sont facturées chaque mois ou chaque année via Stripe, TVA comprise. Vous pouvez résilier à tout moment ; l’offre reste active jusqu’à la fin de la période payée. Les remboursements suivent le délai légal décrit dans les Conditions d’utilisation." },
          { q: "Où sont stockées mes données ?", a: "Les données de compte et de surveillance sont stockées chez des prestataires dans l’UE (Francfort et Pays-Bas). Certains sous-traitants opèrent hors UE ; la Politique de confidentialité les liste avec les garanties appliquées." },
          { q: "Les visiteurs peuvent-ils voir ma page de statut ?", a: "Oui, si vous l’activez. Elle montre uniquement les services que vous sélectionnez, sous les noms que vous choisissez, avec leur disponibilité. Les messages d’erreur, URL de test, détails du serveur et diagnostics IA ne sont pas publiés." },
          { q: "OnControl garantit-il la disponibilité ?", a: "Non. OnControl est un filet de sécurité de surveillance et d’alerte, pas un remplacement de votre propre exploitation. Les Conditions d’utilisation décrivent la disponibilité et la responsabilité." },
          { q: "Comment obtenir de l’aide ?", a: "Écrivez à support@oncontrol.app. La page Contact indique ce qu’il faut inclure." },
        ],
      },
    ],
    cta: { label: "Contacter le support", href: "/contact" },
  },
  ar: {
    eyebrow: "الأسئلة الشائعة",
    title: "أسئلة وإجابات",
    lead: "إجابات قصيرة مبنية على سلوك المنتج والأسعار والشروط وسياسة الخصوصية على هذا الموقع.",
    sections: [
      {
        id: "monitoring",
        title: "المراقبة",
        faqs: [
          { q: "ماذا يمكن أن يراقب OnControl؟", a: "الصفحات وواجهات API وشهادات SSL وأداء المتصفح الحقيقي ورحلات المستخدم، ومع الوكيل الاختياري خدمات الخادم وموارده." },
          { q: "هل يجب تثبيت وكيل؟", a: "لا لفحوصات الصفحة وAPI وSSL والمتصفح الخارجية. الوكيل مطلوب لمراقبة خدمات الخادم وموارده ولتفعيل الإصلاحات." },
          { q: "كم مرة تُنفَّذ الفحوصات؟", a: "القيم الافتراضية: 5 دقائق للصفحات، و1 إلى 5 دقائق لواجهات API، وساعة لـ SSL، و15 دقيقة لفحوصات المتصفح والرحلات، و60 ثانية لنبضة الوكيل. ويمكن لخطتك تحديد الحد الأدنى للفاصل." },
          { q: "ماذا يحدث عند فشل فحص؟", a: "ينتظر OnControl 75 ثانية للأعطال الخارجية، ويبحث عن السبب، ويجمع الأعراض المرتبطة، ويرسل تنبيهاً واحداً مع تشخيص بلغة واضحة." },
        ],
      },
      {
        id: "repair-security",
        title: "الإصلاح والأمان",
        faqs: [
          { q: "هل ينفذ الذكاء الاصطناعي أوامر على خادمي؟", a: "لا. يمكنه فقط اختيار اسم إجراء من قائمة السماح في /etc/oncontrol/actions.json، ويتحقق الوكيل من الإجراء مرة أخرى قبل تنفيذه." },
          { q: "ما أوضاع الإصلاح المتاحة؟", a: "مراقبة (تنبيهات فقط)، وموافقة (تؤكد كل إجراء)، وتلقائي (تُنفذ الإجراءات المسموح بها ضمن حد ساعي مع سجل تدقيق)." },
          { q: "هل يمكن لأحد الوصول إلى خادمي عبر OnControl؟", a: "يجري الوكيل اتصالات صادرة فقط ولا يفتح أي منفذ وارد. ويعمل بمستخدم محدود الصلاحيات، ولا ينفذ بصلاحيات root إلا الإجراءات المسموح بها." },
          { q: "ما قنوات التنبيه المدعومة؟", a: "البريد الإلكتروني وTelegram وDiscord وSlack وwebhooks العامة. وتستخدم التنبيهات لغة حسابك." },
          { q: "هل تُرسل بياناتي إلى مزوّد ذكاء اصطناعي؟", a: "للتشخيص واختيار الإصلاح وتسجيل الرحلات، تُرسل نتائج الفحوصات ورسائل الخطأ ذات الصلة إلى واجهة Claude من Anthropic. وتُخفى أولاً كلمات المرور والرموز ومفاتيح API وأرقام البطاقات وعناوين البريد. ولا تُرسل قيم الرحلات. راجع سياسة الخصوصية." },
        ],
      },
      {
        id: "plans-data",
        title: "الخطط والبيانات والدعم",
        faqs: [
          { q: "هل توجد خطة مجانية؟", a: "نعم. تعرض صفحة الأسعار الخطط والحدود والأسعار الحالية." },
          { q: "كيف تعمل الفوترة والإلغاء؟", a: "تُفوتَر الخطط المدفوعة شهرياً أو سنوياً عبر Stripe شاملة الضريبة. يمكنك الإلغاء في أي وقت، وتبقى الخطة فعالة حتى نهاية الفترة المدفوعة. وتتبع عمليات الاسترجاع المدة القانونية الموضحة في شروط الاستخدام." },
          { q: "أين تُخزَّن بياناتي؟", a: "تُخزَّن بيانات الحساب والمراقبة لدى مزوّدين في الاتحاد الأوروبي (فرانكفورت وهولندا). وبعض المعالِجين يعملون خارج الاتحاد الأوروبي؛ وتذكرهم سياسة الخصوصية مع الضمانات المطبقة." },
          { q: "هل يمكن للزوار رؤية صفحة الحالة الخاصة بي؟", a: "نعم، إذا فعّلتها. وتعرض فقط الخدمات التي تختارها، بالأسماء التي تحددها، مع توفرها. ولا تُنشر رسائل الخطأ وروابط الفحص وتفاصيل الخادم وتشخيصات الذكاء الاصطناعي." },
          { q: "هل يضمن OnControl استمرار الخدمة؟", a: "لا. OnControl شبكة أمان للمراقبة والتنبيه، وليس بديلاً عن تشغيلك الخاص. وتوضح شروط الاستخدام التوفر والمسؤولية." },
          { q: "كيف أحصل على المساعدة؟", a: "راسل support@oncontrol.app. وتوضح صفحة التواصل ما يجب تضمينه." },
        ],
      },
    ],
    cta: { label: "تواصل مع الدعم", href: "/contact" },
  },
};
