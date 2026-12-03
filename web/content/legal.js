// Legal texts for /terms, /privacy and /cookies, in every UI language.
// Keep the three languages in step. The English version prevails in case of difference.
const CONTACT = "support@oncontrol.app";
const FOUNDER = "s.zeghidi@oncontrol.app";
const OPERATOR = {
  en: { h: "Who we are", p: ["OnControl is operated by Said Zeghidi, founder, 4200-399 Porto, Portugal. Contact: " + FOUNDER + " · Support: " + CONTACT + "."] },
  fr: { h: "Qui sommes-nous", p: ["OnControl est exploité par Said Zeghidi, fondateur, 4200-399 Porto, Portugal. Contact : " + FOUNDER + " · Support : " + CONTACT + "."] },
  ar: { h: "من نحن", p: ["يُدار OnControl من قِبل مؤسسه سعيد زغيدي (Said Zeghidi)، 4200-399 بورتو، البرتغال. للتواصل: " + FOUNDER + " · الدعم: " + CONTACT + "."] },
};
const LAW = {
  en: { h: "Governing law", p: ["These terms are governed by Portuguese law. Disputes go to the courts of Porto, Portugal, without depriving consumers of the protection of the mandatory rules and courts of their country of residence."] },
  fr: { h: "Droit applicable", p: ["Ces conditions sont régies par le droit portugais. Les litiges relèvent des tribunaux de Porto (Portugal), sans priver les consommateurs de la protection des règles impératives et des tribunaux de leur pays de résidence."] },
  ar: { h: "القانون الواجب التطبيق", p: ["تخضع هذه الشروط للقانون البرتغالي، وتختص محاكم بورتو (البرتغال) بالنزاعات، دون حرمان المستهلكين من حماية القواعد الآمرة ومحاكم بلد إقامتهم."] },
};
const UPDATED = { en: "3 December 2026", fr: "3 décembre 2026", ar: "3 ديسمبر 2026" };

export const LEGAL = {
  en: {
    terms: {
      title: "Terms of use",
      updated: UPDATED.en,
      intro: "These terms govern your use of OnControl, the website monitoring and automated repair service available at oncontrol.app (the “Service”). By creating an account or using the Service you accept them. If you use the Service for an organization, you accept them on its behalf.",
      sections: [
        { h: "The Service", p: ["OnControl checks websites, APIs, pages, SSL certificates, browser journeys and servers that you connect, alerts you when something fails, and can, if you allow it, ask an AI model to choose a repair action that a software agent then runs on your server."] },
        { h: "Your account", list: ["You must give accurate information and keep your password safe. You are responsible for everything done with your account.", "You must be at least 16 years old, or the age of digital consent in your country if higher.", "Tell us at once at " + CONTACT + " if you suspect unauthorized access."] },
        { h: "Sites, servers and authorization", p: ["You may only add websites, APIs and servers that you own or are expressly authorized to test and manage. Automated checks, browser journeys and the server agent act on your instruction. You are responsible for the load they generate and for any test accounts or credentials you give us.", "Do not use real customer accounts or personal passwords in browser journeys. Values typed in a journey are kept encrypted in a vault, used only to replay that journey, and deleted when you remove or change them. Journeys refuse to click final payment or order buttons; you remain responsible for ending a journey before any real purchase."] },
        { h: "The server agent and automated repairs", list: ["The agent you install connects out to OnControl; it never opens a port on your server.", "It can only run actions listed in the allowlist file on your server (/etc/oncontrol/actions.json). That file is the final authority, and you control it.", "You choose the repair mode for each site: Monitor (no action), Approve (you confirm each action) or Auto (actions run without confirmation, within an hourly limit).", "Auto mode is used at your own risk. AI suggestions can be wrong. You remain responsible for your systems, for keeping backups, and for reviewing the action history."] },
        { h: "Acceptable use", list: ["No monitoring of systems you are not authorized to test, and no use of the Service to attack, overload or scan third parties.", "No attempt to reach internal or private networks through the Service, to bypass its security, or to reverse-engineer it.", "No unlawful, infringing or harmful content in check names, descriptions or journeys.", "No reselling of the Service without our written permission."] },
        { h: "Third-party services", p: ["Alerts may be delivered through email, Telegram, Discord, Slack or webhooks that you configure. Those services are governed by their own terms. We are not responsible for delays or failures in delivery outside our control."] },
        { h: "Fees and refunds", p: ["The Service is currently free during its early-access period. Paid plans are billed monthly or yearly through Stripe, VAT included, and you will never be charged without choosing a plan. You can cancel at any time; the plan then stays active until the end of the period already paid (month or year). You can get a refund of the amount you paid within the period set by law (for consumers in the European Union, 14 days from the payment)."] },
        { h: "Availability and changes", p: ["We work to keep the Service available but do not guarantee it will be uninterrupted or error-free. Monitoring is a safety net, not a replacement for your own operations. We may change or discontinue features; we will give reasonable notice of material changes."] },
        { h: "Intellectual property", p: ["The Service, its software and design belong to OnControl and its licensors. You keep all rights to your data. You give us the limited rights needed to host and process it to provide the Service."] },
        { h: "Disclaimers and liability", p: ["The Service is provided “as is”. To the extent permitted by law, we exclude implied warranties and are not liable for indirect or consequential losses, lost profits, lost data, or damage caused by actions run in Auto mode or by allowlisted actions you defined. Nothing in these terms limits liability that cannot be limited by law."] },
        { h: "Suspension and termination", p: ["You may delete your sites, and delete your account from the dashboard, at any time. We may suspend or close accounts that break these terms or put the Service or others at risk. On closure, we delete your data as described in the Privacy Policy."] },
        { h: "Changes to these terms", p: ["We may update these terms. The date above shows the latest version. If a change is significant, we will notify you by email or in the dashboard before it takes effect. Continuing to use the Service after that means you accept the new terms."] },
        { h: "Contact", p: ["Questions about these terms: " + CONTACT + "."] },
      ],
    },
    privacy: {
      title: "Privacy policy",
      updated: UPDATED.en,
      intro: "This policy explains what personal data OnControl collects, why, where it is stored, and the rights you have. OnControl is the controller of the account data described here.",
      sections: [
        { h: "Data we collect", list: ["Account data: your email address, an encrypted password, and your language preference.", "Monitoring configuration: the sites, URLs, checks, browser journeys and alert channels you add, including any test values typed into journeys (kept encrypted in a vault).", "Monitoring results: response codes, timings, performance metrics, error messages, incident history and, for failed browser runs, a screenshot of the page.", "Server data from the agent: hostname, operating system, versions of installed software, service status, resource usage and the results of repair actions. The agent does not read your files, databases or customer data.", "Alert channel data: email addresses, Telegram chat IDs, and Discord, Slack or webhook URLs you configure.", "Technical logs: IP addresses and request logs kept by our hosting providers for security and debugging."] },
        { h: "Why we use it", table: [["Purpose", "Legal basis (GDPR)"], ["Provide monitoring, alerts and repairs", "Performance of our contract with you"], ["Secure the Service and prevent abuse", "Legitimate interest"], ["Send service emails (confirmation, alerts)", "Performance of contract"], ["Comply with legal obligations", "Legal obligation"]] },
        { h: "Artificial intelligence", p: ["To diagnose incidents, choose repair actions and record browser journeys, we send the relevant check results, error messages, page content seen by our browser and journey descriptions to Anthropic’s Claude API. Before sending, we mask passwords, tokens, API keys, card numbers and email addresses, and values typed by journeys are never sent. Anthropic processes this data on our behalf and does not use API data to train its models by default. Do not put personal data or real passwords in journey descriptions."] },
        { h: "Where data is stored and who processes it", table: [["Provider", "Role", "Location"], ["Supabase", "Database, authentication, screenshots", "EU (Frankfurt)"], ["Railway", "API, scheduler and browser workers", "EU (Netherlands)"], ["Vercel", "Website hosting", "Global edge network"], ["Resend", "Email delivery", "United States"], ["Anthropic", "AI diagnosis and journey recording", "United States"], ["Stripe", "Payments and subscriptions (card details stay with Stripe)", "EU (Ireland) and United States"], ["Cloudflare", "DNS", "Global"], ["Telegram, Discord, Slack", "Only if you enable them as alert channels", "Varies"]], p: ["Transfers outside the EU rely on the European Commission’s standard contractual clauses or an adequacy decision."] },
        { h: "How long we keep it", list: ["Account and configuration data: while your account is open.", "Check results and incidents: up to 90 days, then deleted or aggregated.", "Failure screenshots: only the latest one per check is kept and it is overwritten.", "When you delete your account from the dashboard, your sites, checks, results, screenshots and account are deleted immediately; backups held by our database provider expire within 30 days."] },
        { h: "Your rights", p: ["You can access, correct, export or delete your data, object to or restrict its processing, and withdraw consent where we rely on it. Most data can be changed or deleted directly in the dashboard. For anything else, write to " + CONTACT + ". You can also complain to a data protection authority; in Portugal this is the CNPD (cnpd.pt)."] },
        { h: "Security", list: ["Data is encrypted in transit (HTTPS) and at rest by our providers.", "Row-level security ensures each account only sees its own sites.", "Agent keys are stored only as hashes; enrollment tokens are single-use.", "Our browser refuses to visit private or internal network addresses."] },
        { h: "Children", p: ["The Service is not intended for anyone under 16, and we do not knowingly collect their data."] },
        { h: "Changes", p: ["We will post updates here and notify you of significant changes by email or in the dashboard."] },
        { h: "Contact", p: ["Privacy questions and requests: " + CONTACT + "."] },
      ],
    },
    cookies: {
      title: "Cookie policy",
      updated: UPDATED.en,
      intro: "OnControl uses no advertising or analytics cookies and no third-party trackers. We only store what is strictly necessary for the site to work, so we do not show a consent banner.",
      sections: [
        { h: "What we store", table: [["Name", "Type", "Purpose", "Duration"], ["sb-…-auth-token", "Local storage", "Keeps you signed in to the dashboard", "Until you sign out"], ["oc-locale", "Local storage", "Remembers your language", "Until you clear it"]], p: ["These items stay in your browser. They are not used to track you across sites."] },
        { h: "Third parties", p: ["We do not load advertising networks, social media widgets or analytics scripts. Our hosting providers may set strictly necessary security cookies (for example to protect against attacks)."] },
        { h: "Managing storage", p: ["You can clear local storage and cookies in your browser settings at any time. If you do, you will be signed out and the site will return to its default language."] },
        { h: "Changes", p: ["If we ever add non-essential cookies, we will update this page and ask for your consent first."] },
        { h: "Contact", p: ["Questions: " + CONTACT + "."] },
      ],
    },
  },

  fr: {
    terms: {
      title: "Conditions d’utilisation",
      updated: UPDATED.fr,
      intro: "Ces conditions régissent votre utilisation d’OnControl, le service de surveillance de sites et de réparation automatisée disponible sur oncontrol.app (le « Service »). En créant un compte ou en utilisant le Service, vous les acceptez. Si vous l’utilisez pour une organisation, vous les acceptez en son nom.",
      sections: [
        { h: "Le Service", p: ["OnControl vérifie les sites, API, pages, certificats SSL, parcours navigateur et serveurs que vous connectez, vous alerte en cas de panne et peut, si vous l’autorisez, demander à un modèle d’IA de choisir une action de réparation qu’un agent logiciel exécute ensuite sur votre serveur."] },
        { h: "Votre compte", list: ["Vous devez fournir des informations exactes et protéger votre mot de passe. Vous êtes responsable de toute activité sur votre compte.", "Vous devez avoir au moins 16 ans, ou l’âge du consentement numérique de votre pays s’il est plus élevé.", "Prévenez-nous immédiatement à " + CONTACT + " en cas d’accès non autorisé suspecté."] },
        { h: "Sites, serveurs et autorisation", p: ["Vous ne pouvez ajouter que des sites, API et serveurs dont vous êtes propriétaire ou que vous êtes expressément autorisé à tester et gérer. Les tests, parcours navigateur et l’agent agissent sur votre instruction. Vous êtes responsable de la charge qu’ils génèrent et des comptes de test ou identifiants que vous nous confiez.", "N’utilisez pas de vrais comptes clients ni de mots de passe personnels dans les parcours. Les valeurs saisies dans un parcours sont conservées chiffrées dans un coffre, utilisées uniquement pour rejouer ce parcours et supprimées quand vous les retirez ou les modifiez. Les parcours refusent de cliquer sur les boutons finaux de paiement ou de commande ; il vous revient d’arrêter un parcours avant tout achat réel."] },
        { h: "L’agent serveur et les réparations automatiques", list: ["L’agent que vous installez se connecte vers OnControl ; il n’ouvre jamais de port sur votre serveur.", "Il ne peut exécuter que les actions listées dans le fichier d’autorisation de votre serveur (/etc/oncontrol/actions.json). Ce fichier a le dernier mot, et vous le contrôlez.", "Vous choisissez le mode de réparation de chaque site : Surveiller (aucune action), Approuver (vous confirmez chaque action) ou Auto (les actions s’exécutent sans confirmation, dans une limite horaire).", "Le mode Auto est utilisé à vos risques. Les suggestions de l’IA peuvent être erronées. Vous restez responsable de vos systèmes, de vos sauvegardes et du suivi de l’historique des actions."] },
        { h: "Usage acceptable", list: ["Pas de surveillance de systèmes que vous n’êtes pas autorisé à tester, ni d’utilisation du Service pour attaquer, surcharger ou scanner des tiers.", "Pas de tentative d’atteindre des réseaux internes ou privés via le Service, d’en contourner la sécurité ou de le rétro-concevoir.", "Pas de contenu illégal, contrefaisant ou nuisible dans les noms, descriptions ou parcours.", "Pas de revente du Service sans notre accord écrit."] },
        { h: "Services tiers", p: ["Les alertes peuvent passer par l’email, Telegram, Discord, Slack ou des webhooks que vous configurez. Ces services sont régis par leurs propres conditions. Nous ne sommes pas responsables des retards ou échecs de livraison hors de notre contrôle."] },
        { h: "Tarifs et remboursement", p: ["Le Service est actuellement gratuit pendant sa période d’accès anticipé. Les offres payantes sont facturées chaque mois ou chaque année via Stripe, TVA comprise, et rien ne vous sera facturé sans que vous choisissiez une offre. Vous pouvez résilier à tout moment ; l’offre reste active jusqu’à la fin de la période déjà payée (mois ou année). Vous pouvez obtenir le remboursement du montant payé dans le délai prévu par la loi (pour les consommateurs de l’Union européenne, 14 jours à compter du paiement)."] },
        { h: "Disponibilité et évolutions", p: ["Nous faisons notre possible pour que le Service soit disponible, sans garantir qu’il soit ininterrompu ou exempt d’erreurs. La surveillance est un filet de sécurité, pas un remplacement de votre propre exploitation. Nous pouvons modifier ou arrêter des fonctionnalités ; les changements importants seront annoncés avec un préavis raisonnable."] },
        { h: "Propriété intellectuelle", p: ["Le Service, son logiciel et son design appartiennent à OnControl et à ses concédants. Vous conservez tous les droits sur vos données et nous accordez uniquement les droits nécessaires pour les héberger et les traiter afin de fournir le Service."] },
        { h: "Garanties et responsabilité", p: ["Le Service est fourni « en l’état ». Dans la mesure permise par la loi, nous excluons les garanties implicites et ne sommes pas responsables des pertes indirectes, manque à gagner, pertes de données ou dommages causés par des actions exécutées en mode Auto ou par des actions que vous avez autorisées. Rien ici ne limite une responsabilité qui ne peut l’être légalement."] },
        { h: "Suspension et résiliation", p: ["Vous pouvez supprimer vos sites, et supprimer votre compte depuis le tableau de bord, à tout moment. Nous pouvons suspendre ou fermer un compte qui enfreint ces conditions ou met en danger le Service ou d’autres personnes. À la fermeture, vos données sont supprimées comme décrit dans la Politique de confidentialité."] },
        { h: "Modification des conditions", p: ["Nous pouvons mettre à jour ces conditions. La date ci-dessus indique la version en vigueur. En cas de changement important, nous vous prévenons par email ou dans le tableau de bord avant son entrée en vigueur. Continuer à utiliser le Service ensuite vaut acceptation."] },
        { h: "Contact", p: ["Questions sur ces conditions : " + CONTACT + "."] },
      ],
    },
    privacy: {
      title: "Politique de confidentialité",
      updated: UPDATED.fr,
      intro: "Cette politique explique quelles données personnelles OnControl collecte, pourquoi, où elles sont stockées et quels sont vos droits. OnControl est responsable du traitement des données de compte décrites ici.",
      sections: [
        { h: "Données collectées", list: ["Données de compte : votre adresse email, un mot de passe chiffré et votre langue.", "Configuration : les sites, URL, tests, parcours navigateur et canaux d’alerte que vous ajoutez, y compris les valeurs de test saisies dans les parcours (conservées chiffrées dans un coffre).", "Résultats : codes de réponse, temps, métriques de performance, messages d’erreur, historique des incidents et, pour un parcours en échec, une capture d’écran de la page.", "Données serveur envoyées par l’agent : nom d’hôte, système, versions des logiciels installés, état des services, utilisation des ressources et résultats des réparations. L’agent ne lit pas vos fichiers, bases de données ni données clients.", "Canaux d’alerte : adresses email, identifiants de discussion Telegram et URL Discord, Slack ou webhook que vous configurez.", "Journaux techniques : adresses IP et journaux de requêtes conservés par nos hébergeurs pour la sécurité et le dépannage."] },
        { h: "Finalités", table: [["Finalité", "Base légale (RGPD)"], ["Fournir la surveillance, les alertes et les réparations", "Exécution du contrat"], ["Sécuriser le Service et prévenir les abus", "Intérêt légitime"], ["Envoyer les emails de service (confirmation, alertes)", "Exécution du contrat"], ["Respecter nos obligations légales", "Obligation légale"]] },
        { h: "Intelligence artificielle", p: ["Pour diagnostiquer les incidents, choisir les réparations et enregistrer les parcours, nous envoyons à l’API Claude d’Anthropic les résultats des tests concernés, les messages d’erreur, le contenu des pages vu par notre navigateur et les descriptions de parcours. Avant l’envoi, nous masquons mots de passe, jetons, clés d’API, numéros de carte et adresses email, et les valeurs saisies par les parcours ne sont jamais envoyées. Anthropic traite ces données pour notre compte et n’utilise pas par défaut les données de l’API pour entraîner ses modèles. N’indiquez ni données personnelles ni vrais mots de passe dans les descriptions de parcours."] },
        { h: "Lieux de stockage et sous-traitants", table: [["Prestataire", "Rôle", "Localisation"], ["Supabase", "Base de données, authentification, captures", "UE (Francfort)"], ["Railway", "API, planificateur et navigateurs", "UE (Pays-Bas)"], ["Vercel", "Hébergement du site", "Réseau mondial"], ["Resend", "Envoi des emails", "États-Unis"], ["Anthropic", "Diagnostic IA et enregistrement des parcours", "États-Unis"], ["Stripe", "Paiements et abonnements (les données de carte restent chez Stripe)", "UE (Irlande) et États-Unis"], ["Cloudflare", "DNS", "Mondial"], ["Telegram, Discord, Slack", "Uniquement si vous les activez comme canaux", "Variable"]], p: ["Les transferts hors UE reposent sur les clauses contractuelles types de la Commission européenne ou une décision d’adéquation."] },
        { h: "Durée de conservation", list: ["Compte et configuration : tant que votre compte est ouvert.", "Résultats et incidents : jusqu’à 90 jours, puis supprimés ou agrégés.", "Captures d’échec : seule la dernière par test est conservée, puis remplacée.", "Quand vous supprimez votre compte depuis le tableau de bord, vos sites, tests, résultats, captures et votre compte sont effacés immédiatement ; les sauvegardes de notre hébergeur de base de données expirent sous 30 jours."] },
        { h: "Vos droits", p: ["Vous pouvez accéder à vos données, les rectifier, les exporter ou les supprimer, vous opposer à leur traitement ou le limiter, et retirer votre consentement lorsqu’il s’applique. La plupart des données se modifient ou se suppriment directement dans le tableau de bord. Pour le reste, écrivez à " + CONTACT + ". Vous pouvez aussi saisir une autorité de protection des données ; au Portugal, la CNPD (cnpd.pt), en France, la CNIL."] },
        { h: "Sécurité", list: ["Les données sont chiffrées en transit (HTTPS) et au repos chez nos prestataires.", "La sécurité au niveau des lignes garantit que chaque compte ne voit que ses sites.", "Les clés d’agent ne sont stockées que sous forme d’empreinte ; les jetons d’inscription sont à usage unique.", "Notre navigateur refuse de visiter des adresses de réseaux privés ou internes."] },
        { h: "Mineurs", p: ["Le Service ne s’adresse pas aux moins de 16 ans et nous ne collectons pas sciemment leurs données."] },
        { h: "Modifications", p: ["Les mises à jour sont publiées ici et les changements importants vous sont signalés par email ou dans le tableau de bord."] },
        { h: "Contact", p: ["Questions et demandes : " + CONTACT + "."] },
      ],
    },
    cookies: {
      title: "Politique de cookies",
      updated: UPDATED.fr,
      intro: "OnControl n’utilise aucun cookie publicitaire ou de mesure d’audience, ni aucun traceur tiers. Nous ne stockons que le strict nécessaire au fonctionnement du site, c’est pourquoi aucun bandeau de consentement n’est affiché.",
      sections: [
        { h: "Ce que nous stockons", table: [["Nom", "Type", "Rôle", "Durée"], ["sb-…-auth-token", "Stockage local", "Vous garder connecté au tableau de bord", "Jusqu’à la déconnexion"], ["oc-locale", "Stockage local", "Mémoriser votre langue", "Jusqu’à effacement"]], p: ["Ces éléments restent dans votre navigateur et ne servent pas à vous suivre sur d’autres sites."] },
        { h: "Tiers", p: ["Nous ne chargeons ni régie publicitaire, ni widget de réseau social, ni script d’audience. Nos hébergeurs peuvent poser des cookies de sécurité strictement nécessaires (par exemple contre les attaques)."] },
        { h: "Gérer le stockage", p: ["Vous pouvez effacer le stockage local et les cookies dans les réglages de votre navigateur. Vous serez alors déconnecté et le site reviendra à sa langue par défaut."] },
        { h: "Modifications", p: ["Si nous ajoutons un jour des cookies non essentiels, nous mettrons cette page à jour et demanderons d’abord votre consentement."] },
        { h: "Contact", p: ["Questions : " + CONTACT + "."] },
      ],
    },
  },

  ar: {
    terms: {
      title: "شروط الاستخدام",
      updated: UPDATED.ar,
      intro: "تحكم هذه الشروط استخدامك لـ OnControl، خدمة مراقبة المواقع والإصلاح الآلي المتاحة على oncontrol.app (\"الخدمة\"). بإنشاء حساب أو استخدام الخدمة فأنت توافق عليها. وإذا كنت تستخدمها لصالح مؤسسة فأنت توافق عليها نيابةً عنها.",
      sections: [
        { h: "الخدمة", p: ["يفحص OnControl المواقع وواجهات API والصفحات وشهادات SSL ورحلات المتصفح والخوادم التي تربطها، وينبهك عند حدوث عطل، ويمكنه — إن سمحت بذلك — أن يطلب من نموذج ذكاء اصطناعي اختيار إجراء إصلاح ينفذه وكيل برمجي على خادمك."] },
        { h: "حسابك", list: ["يجب أن تقدم معلومات صحيحة وأن تحافظ على كلمة المرور. أنت مسؤول عن كل ما يتم من خلال حسابك.", "يجب ألا يقل عمرك عن 16 عاماً، أو سن الموافقة الرقمية في بلدك إن كان أعلى.", "أبلغنا فوراً على " + CONTACT + " إذا اشتبهت في دخول غير مصرح به."] },
        { h: "المواقع والخوادم والتفويض", p: ["لا يجوز لك إضافة إلا المواقع وواجهات API والخوادم التي تملكها أو المفوَّض صراحةً باختبارها وإدارتها. تعمل الفحوصات ورحلات المتصفح والوكيل بناءً على تعليماتك، وأنت مسؤول عن الحِمل الذي تُحدثه وعن الحسابات التجريبية أو بيانات الدخول التي تعطيها لنا.", "لا تستعمل حسابات عملاء حقيقية أو كلمات مرور شخصية في رحلات المتصفح؛ فالقيم المكتوبة في الرحلة تُحفظ مشفّرة في خزنة، ولا تُستعمل إلا لإعادة تشغيل تلك الرحلة، وتُحذف عند إزالتها أو تغييرها. وترفض الرحلات الضغط على أزرار الدفع أو تأكيد الطلب النهائية، وتبقى مسؤولاً عن إيقاف الرحلة قبل أي عملية شراء حقيقية."] },
        { h: "وكيل الخادم والإصلاح الآلي", list: ["الوكيل الذي تثبّته يتصل خارجياً بـ OnControl، ولا يفتح أي منفذ على خادمك.", "لا يمكنه تنفيذ إلا الإجراءات المذكورة في ملف السماح على خادمك (/etc/oncontrol/actions.json). هذا الملف هو المرجع النهائي وأنت من يتحكم فيه.", "تختار وضع الإصلاح لكل موقع: مراقبة (دون أي إجراء)، أو موافقة (تؤكد كل إجراء)، أو تلقائي (تُنفَّذ الإجراءات دون تأكيد ضمن حد ساعي).", "استخدام الوضع التلقائي على مسؤوليتك. قد تخطئ اقتراحات الذكاء الاصطناعي، وتبقى مسؤولاً عن أنظمتك ونسخك الاحتياطية ومراجعة سجل الإجراءات."] },
        { h: "الاستخدام المقبول", list: ["لا مراقبة لأنظمة غير مفوَّض باختبارها، ولا استخدام للخدمة لمهاجمة أطراف أخرى أو إغراقها أو فحصها.", "لا محاولة للوصول إلى شبكات داخلية أو خاصة عبر الخدمة، أو تجاوز حمايتها، أو الهندسة العكسية لها.", "لا محتوى غير قانوني أو منتهك أو ضار في أسماء الفحوصات أو أوصافها أو الرحلات.", "لا إعادة بيع للخدمة دون إذن كتابي منا."] },
        { h: "خدمات الأطراف الأخرى", p: ["قد تصل التنبيهات عبر البريد أو Telegram أو Discord أو Slack أو webhooks تقوم بإعدادها، وتخضع هذه الخدمات لشروطها الخاصة. لسنا مسؤولين عن التأخير أو الإخفاق في التسليم الخارج عن سيطرتنا."] },
        { h: "الرسوم والاسترجاع", p: ["الخدمة مجانية حالياً خلال فترة الوصول المبكر. تُفوتَر الخطط المدفوعة شهرياً أو سنوياً عبر Stripe شاملة الضريبة، ولن تُحاسَب على أي شيء دون اختيارك لخطة. يمكنك الإلغاء في أي وقت، وتبقى الخطة فعّالة حتى نهاية الفترة المدفوعة (شهر أو سنة). ويمكنك استرجاع المبلغ الذي دفعته خلال المدة التي ينص عليها القانون (14 يوماً من تاريخ الدفع للمستهلكين في الاتحاد الأوروبي)."] },
        { h: "التوفر والتغييرات", p: ["نعمل على إبقاء الخدمة متاحة دون ضمان أن تكون دون انقطاع أو أخطاء. المراقبة شبكة أمان وليست بديلاً عن تشغيلك الخاص. قد نغيّر الميزات أو نوقفها، وسنعلن التغييرات الجوهرية بمهلة معقولة."] },
        { h: "الملكية الفكرية", p: ["الخدمة وبرمجياتها وتصميمها ملك لـ OnControl والجهات المرخِّصة لها. تحتفظ بجميع الحقوق في بياناتك، وتمنحنا فقط الحقوق اللازمة لاستضافتها ومعالجتها لتقديم الخدمة."] },
        { h: "إخلاء المسؤولية وحدودها", p: ["تُقدَّم الخدمة \"كما هي\". وفي الحدود التي يسمح بها القانون، نستبعد الضمانات الضمنية ولا نتحمل الخسائر غير المباشرة أو فوات الأرباح أو فقدان البيانات أو الأضرار الناتجة عن إجراءات نُفذت في الوضع التلقائي أو إجراءات سمحتَ بها."] },
        { h: "الإيقاف والإنهاء", p: ["يمكنك حذف مواقعك، وحذف حسابك من لوحة التحكم، في أي وقت. يجوز لنا إيقاف أو إغلاق الحسابات التي تخالف هذه الشروط أو تعرّض الخدمة أو غيرها للخطر. عند الإغلاق تُحذف بياناتك كما هو موضح في سياسة الخصوصية."] },
        { h: "تعديل الشروط", p: ["قد نحدّث هذه الشروط، ويبيّن التاريخ أعلاه النسخة السارية. عند حدوث تغيير جوهري نبلغك بالبريد أو في لوحة التحكم قبل سريانه، ويعني استمرارك في استخدام الخدمة بعد ذلك قبولك للشروط الجديدة."] },
        { h: "التواصل", p: ["للاستفسارات حول هذه الشروط: " + CONTACT + "."] },
      ],
    },
    privacy: {
      title: "سياسة الخصوصية",
      updated: UPDATED.ar,
      intro: "توضح هذه السياسة البيانات الشخصية التي يجمعها OnControl، ولماذا، وأين تُخزَّن، وما حقوقك. OnControl هو المسؤول عن معالجة بيانات الحساب الموضحة هنا.",
      sections: [
        { h: "البيانات التي نجمعها", list: ["بيانات الحساب: بريدك الإلكتروني، وكلمة مرور مشفّرة، ولغتك المفضلة.", "إعدادات المراقبة: المواقع والروابط والفحوصات ورحلات المتصفح وقنوات التنبيه التي تضيفها، بما فيها القيم التجريبية المكتوبة في الرحلات (محفوظة مشفّرة في خزنة).", "نتائج المراقبة: رموز الاستجابة والأزمنة ومقاييس الأداء ورسائل الخطأ وسجل الحوادث، ولقطة شاشة للصفحة عند فشل رحلة متصفح.", "بيانات الخادم من الوكيل: اسم المضيف ونظام التشغيل وإصدارات البرمجيات المثبتة وحالة الخدمات واستهلاك الموارد ونتائج إجراءات الإصلاح. لا يقرأ الوكيل ملفاتك أو قواعد بياناتك أو بيانات عملائك.", "بيانات قنوات التنبيه: عناوين البريد ومعرّفات محادثات Telegram وروابط Discord وSlack وwebhook التي تضبطها.", "السجلات التقنية: عناوين IP وسجلات الطلبات التي يحتفظ بها مزودو الاستضافة لأغراض الأمان وحل المشكلات."] },
        { h: "أغراض الاستخدام", table: [["الغرض", "الأساس القانوني (GDPR)"], ["تقديم المراقبة والتنبيهات والإصلاح", "تنفيذ العقد معك"], ["تأمين الخدمة ومنع إساءة الاستخدام", "المصلحة المشروعة"], ["إرسال رسائل الخدمة (التأكيد، التنبيهات)", "تنفيذ العقد"], ["الامتثال للالتزامات القانونية", "التزام قانوني"]] },
        { h: "الذكاء الاصطناعي", p: ["لتشخيص الحوادث واختيار إجراءات الإصلاح وتسجيل رحلات المتصفح، نرسل إلى واجهة Claude من Anthropic نتائج الفحوصات المعنية ورسائل الخطأ ومحتوى الصفحات الذي يراه متصفحنا وأوصاف الرحلات. قبل الإرسال نُخفي كلمات المرور والرموز ومفاتيح API وأرقام البطاقات وعناوين البريد، ولا تُرسل أبداً القيم التي تكتبها الرحلات. تعالج Anthropic هذه البيانات نيابةً عنا ولا تستخدم بيانات الواجهة افتراضياً لتدريب نماذجها. لا تضع بيانات شخصية أو كلمات مرور حقيقية في أوصاف الرحلات."] },
        { h: "أماكن التخزين والجهات المعالِجة", table: [["المزوّد", "الدور", "الموقع"], ["Supabase", "قاعدة البيانات والمصادقة ولقطات الشاشة", "الاتحاد الأوروبي (فرانكفورت)"], ["Railway", "الواجهة البرمجية والمجدول والمتصفحات", "الاتحاد الأوروبي (هولندا)"], ["Vercel", "استضافة الموقع", "شبكة عالمية"], ["Resend", "إرسال البريد", "الولايات المتحدة"], ["Anthropic", "التشخيص بالذكاء الاصطناعي وتسجيل الرحلات", "الولايات المتحدة"], ["Stripe", "المدفوعات والاشتراكات (تبقى بيانات البطاقة لدى Stripe)", "الاتحاد الأوروبي (أيرلندا) والولايات المتحدة"], ["Cloudflare", "DNS", "عالمي"], ["Telegram وDiscord وSlack", "فقط إذا فعّلتها كقنوات تنبيه", "متفاوت"]], p: ["تستند عمليات النقل خارج الاتحاد الأوروبي إلى البنود التعاقدية النموذجية للمفوضية الأوروبية أو قرار كفاية."] },
        { h: "مدة الاحتفاظ", list: ["بيانات الحساب والإعدادات: طالما بقي حسابك مفتوحاً.", "نتائج الفحوصات والحوادث: حتى 90 يوماً ثم تُحذف أو تُجمَّع.", "لقطات الفشل: تُحفظ آخر لقطة فقط لكل فحص ويُستبدل بها ما سبقها.", "عند حذف حسابك من لوحة التحكم تُحذف مواقعك وفحوصاتك ونتائجك ولقطاتك وحسابك فوراً، وتنتهي النسخ الاحتياطية لدى مزوّد قاعدة البيانات خلال 30 يوماً."] },
        { h: "حقوقك", p: ["يحق لك الاطلاع على بياناتك وتصحيحها وتصديرها وحذفها، والاعتراض على معالجتها أو تقييدها، وسحب موافقتك حيث نعتمد عليها. يمكن تعديل معظم البيانات أو حذفها مباشرة من لوحة التحكم، ولغير ذلك راسلنا على " + CONTACT + ". كما يمكنك تقديم شكوى إلى هيئة لحماية البيانات، وهي في البرتغال اللجنة الوطنية لحماية البيانات CNPD (cnpd.pt)."] },
        { h: "الأمان", list: ["البيانات مشفّرة أثناء النقل (HTTPS) وأثناء التخزين لدى مزوّدينا.", "أمان على مستوى الصفوف يضمن أن كل حساب لا يرى إلا مواقعه.", "مفاتيح الوكيل تُخزَّن كبصمات فقط، ورموز التسجيل تُستعمل مرة واحدة.", "يرفض متصفحنا زيارة عناوين الشبكات الخاصة أو الداخلية."] },
        { h: "القاصرون", p: ["الخدمة غير موجهة لمن هم دون 16 عاماً، ولا نجمع بياناتهم عن علم."] },
        { h: "التغييرات", p: ["ننشر التحديثات هنا ونبلغك بالتغييرات الجوهرية بالبريد أو في لوحة التحكم."] },
        { h: "التواصل", p: ["للأسئلة والطلبات المتعلقة بالخصوصية: " + CONTACT + "."] },
      ],
    },
    cookies: {
      title: "سياسة ملفات تعريف الارتباط",
      updated: UPDATED.ar,
      intro: "لا يستخدم OnControl أي ملفات تعريف ارتباط إعلانية أو تحليلية، ولا أي أدوات تتبّع من أطراف أخرى. نخزّن فقط ما هو ضروري لعمل الموقع، ولذلك لا نعرض شريط طلب موافقة.",
      sections: [
        { h: "ما نخزّنه", table: [["الاسم", "النوع", "الغرض", "المدة"], ["sb-…-auth-token", "تخزين محلي", "إبقاؤك مسجلاً في لوحة التحكم", "حتى تسجيل الخروج"], ["oc-locale", "تخزين محلي", "تذكّر لغتك", "حتى تمسحه"]], p: ["تبقى هذه العناصر في متصفحك ولا تُستعمل لتتبّعك عبر المواقع."] },
        { h: "الأطراف الأخرى", p: ["لا نحمّل شبكات إعلانية ولا أدوات شبكات اجتماعية ولا سكربتات تحليل. قد يضع مزودو الاستضافة ملفات أمان ضرورية فقط (مثلاً للحماية من الهجمات)."] },
        { h: "إدارة التخزين", p: ["يمكنك مسح التخزين المحلي وملفات تعريف الارتباط من إعدادات متصفحك في أي وقت، وعندها سيتم تسجيل خروجك ويعود الموقع إلى لغته الافتراضية."] },
        { h: "التغييرات", p: ["إذا أضفنا يوماً ملفات غير ضرورية فسنحدّث هذه الصفحة ونطلب موافقتك أولاً."] },
        { h: "التواصل", p: ["للاستفسارات: " + CONTACT + "."] },
      ],
    },
  },
};

// Operator identity first in every document; governing law just before the contact section of the terms.
for (const l of Object.keys(LEGAL)) {
  for (const d of ["terms", "privacy", "cookies"]) LEGAL[l][d].sections.unshift(OPERATOR[l]);
  const t = LEGAL[l].terms.sections;
  t.splice(t.length - 1, 0, LAW[l]);
}
