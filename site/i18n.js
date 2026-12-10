/* Golem: language switch (English, Español, Français, 简体中文).
   The pages are written in English. This file swaps visible text, labels and the page title for the chosen
   language, including text the page's own scripts add later, and puts everything back when switching. */
(() => {
const LANGS = [['en', 'EN', 'English (US)', 'en'], ['es', 'ES', 'Español', 'es'], ['fr', 'FR', 'Français', 'fr'], ['zh', '中文', '简体中文', 'zh-CN']];
const WORD = { en: 'Language', es: 'Idioma', fr: 'Langue', zh: '语言' };

/* one line per string: English | Español | Français | 简体中文 */
const DATA = `
Skip to the product | Saltar al producto | Aller au produit | 跳到产品
How it works | Cómo funciona | Comment ça marche | 工作原理
Use cases | Casos de uso | Cas d’usage | 使用场景
The plates | Las láminas | Les planches | 插画
Blind test | Prueba a ciegas | Test à l’aveugle | 盲测
Team | Equipo | Équipe | 团队
FAQ | Preguntas | FAQ | 常见问题
Join the beta | Únete a la beta | Rejoindre la bêta | 加入内测
Private beta · an AI ghostwriter trained on one voice | Beta privada · un escritor fantasma con IA entrenado en una sola voz | Bêta privée · un prête-plume IA entraîné sur une seule voix | 内测中 · 只学一种声音的 AI 代笔
You have the thought. | Tú tienes la idea. | Vous avez l’idée. | 想法是你的。
We have the | Nosotros, las | Nous avons les | 我们负责
words | palabras | mots | 文字
A ghostwriter for every | Un escritor fantasma para cada | Un prête-plume pour chaque | 代笔服务，献给每一位
founder. | fundador. | fondateur. | 创始人。
newsletter writer. | autor de newsletter. | auteur de newsletter. | 通讯作者。
researcher. | investigador. | chercheur. | 研究者。
engineer who posts. | ingeniero que publica. | ingénieur qui publie. | 爱发帖的工程师。
student with a story. | estudiante con una historia. | étudiant qui a une histoire. | 有故事的学生。
operator. | operador. | responsable des opérations. | 运营者。
founder, newsletter writer, researcher, engineer, student and operator. | fundador, autor de newsletter, investigador, ingeniero, estudiante y operador. | fondateur, auteur de newsletter, chercheur, ingénieur, étudiant et responsable des opérations. | 创始人、通讯作者、研究者、工程师、学生和运营者。
Golem measures your voice from writing you’ve already done, drafts posts, threads, newsletters and emails inside it, and learns from every edit. Nothing goes out until you approve it. | Golem mide tu voz a partir de lo que ya has escrito, redacta con ella publicaciones, hilos, newsletters y correos, y aprende de cada edición. Nada sale hasta que tú lo apruebas. | Golem mesure votre voix à partir de ce que vous avez déjà écrit, rédige avec elle posts, fils, newsletters et e-mails, et apprend de chaque modification. Rien ne part sans votre accord. | Golem 从你已经写过的文字中测量你的声音，用它起草帖子、推文串、通讯和邮件，并从每一次修改中学习。没有你的批准，什么都不会发出。
Book a call | Reservar una llamada | Réserver un appel | 预约通话
Can you tell? Take the blind test → | ¿Notas la diferencia? Haz la prueba a ciegas → | Saurez-vous faire la différence ? Faites le test à l’aveugle → | 你分得出吗？来做盲测 →
Your own fine-tuned model | Tu propio modelo ajustado | Votre propre modèle affiné | 专属于你的微调模型
Never posts for you | Nunca publica por ti | Ne publie jamais à votre place | 从不替你发布
Never trains on anyone else | Nunca se entrena con nadie más | Ne s’entraîne jamais sur quelqu’un d’autre | 从不用别人的文字训练
Illustrative mock-up | Maqueta ilustrativa | Maquette illustrative | 示意图
X thread | Hilo de X | Fil X | X 推文串
Email | Correo | E-mail | 邮件
Blog | Blog | Blog | 博客
Newsletter | Newsletter | Newsletter | 通讯
Investor | correo | e-mail | 邮件
Your notes | Tus notas | Vos notes | 你的笔记
hired first eng, took 4 months, 2 offers fell through (my fault), honest pitch worked | contratada 1.ª ingeniera, 4 meses, 2 ofertas caídas (culpa mía), funcionó ser honesta | 1re ingé recrutée, 4 mois, 2 offres ratées (ma faute), le pitch honnête a marché | 招到首位工程师，花了 4 个月，丢了 2 个 offer（我的错），坦诚介绍管用
Format | Formato | Format | 格式
LinkedIn post | Publicación de LinkedIn | Post LinkedIn | LinkedIn 帖子
Length | Extensión | Longueur | 长度
~70 words | ~70 palabras | ~70 mots | 约 70 词
Samples | Muestras | Échantillons | 样本
14 pieces · 3,420 words | 14 textos · 3.420 palabras | 14 textes · 3 420 mots | 14 篇 · 3,420 词
Edits learned | Ediciones aprendidas | Modifications apprises | 已学习的修改
38 pairs | 38 pares | 38 paires | 38 组
Draft A | Borrador A | Brouillon A | 草稿 A
Draft B | Borrador B | Brouillon B | 草稿 B
Waiting for your approval | Esperando tu aprobación | En attente de votre validation | 等待你的批准
We hired our first engineer last week. | La semana pasada contratamos a nuestra primera ingeniera. | La semaine dernière, nous avons recruté notre première ingénieure. | 上周我们招到了第一位工程师。
It took four months. | Nos llevó cuatro meses. | Il a fallu quatre mois. | 花了四个月。
Two offers fell through. | Dos ofertas se cayeron. | Deux offres sont tombées à l’eau. | 两个 offer 黄了。
One because I lowballed, one because I waited a week to reply. Both on me. | Una porque ofrecí demasiado poco, otra porque tardé una semana en responder. Las dos, culpa mía. | L’une parce que j’ai proposé trop bas, l’autre parce que j’ai mis une semaine à répondre. Les deux fois, ma faute. | 一个是我开价太低，一个是我拖了一周才回复。两次都怪我。
What finally worked: | Lo que al final funcionó: | Ce qui a fini par marcher : | 最后奏效的是：
I stopped pitching the company and started describing | dejé de vender la empresa y empecé a describir | j’ai arrêté de vendre l’entreprise et j’ai commencé à décrire | 我不再推销公司，而是开始描述
the actual mess they’d walk into | el caos real en el que iban a entrar | le vrai bazar dans lequel ils allaient arriver | 他们将要接手的真实烂摊子
Edit | Editar | Modifier | 编辑
Approve | Aprobar | Valider | 批准
Save edit | Guardar edición | Enregistrer | 保存修改
Editing: your changes become a lesson | Editando: tus cambios se convierten en una lección | Modification : vos changements deviennent une leçon | 编辑中：你的改动会成为一课
Edit saved as a lesson | Edición guardada como lección | Modification enregistrée comme leçon | 修改已存为一课
Voice profile · Maya R. | Perfil de voz · Maya R. | Profil de voix · Maya R. | 声音档案 · Maya R.
Sentence length | Longitud de frase | Longueur des phrases | 句子长度
8.4 words | 8,4 palabras | 8,4 mots | 8.4 词
Opens with | Empieza con | Commence par | 开头方式
a plain fact | un hecho simple | un fait simple | 平实的事实
Mistakes | Errores | Erreurs | 错误
owns them, briefly | los asume, en pocas palabras | les assume, brièvement | 简短地承认
Punctuation | Puntuación | Ponctuation | 标点
colons, no semicolons | dos puntos, sin punto y coma | deux-points, pas de points-virgules | 用冒号，不用分号
Endings | Finales | Fins | 结尾
a concrete detail | un detalle concreto | un détail concret | 一个具体细节
Blocked phrases | Frases bloqueadas | Expressions bloquées | 屏蔽的套话
thrilled to announce | encantados de anunciar | ravis d’annoncer | 激动地宣布
journey | viaje | aventure | 旅程
game-changer | revolucionario | révolutionnaire | 颠覆性
invaluable lessons | lecciones invaluables | leçons inestimables | 宝贵的经验
fast-paced landscape | entorno vertiginoso | paysage en constante évolution | 瞬息万变的环境
voice match vs. her samples | coincidencia de voz con sus muestras | correspondance avec ses échantillons | 与她的样本的声音匹配度
Drafts formatted for wherever you post | Borradores con el formato de donde publiques | Des brouillons au format de chaque plateforme | 按你发布的平台排版的草稿
An illustrative mock-up of the drafting screen; the numbers are examples. Switch the channel to see the same notes drafted for each place, and hover a habit to see it in the draft. Golem doesn’t post for you: you approve, then paste. | Maqueta ilustrativa de la pantalla de redacción; las cifras son ejemplos. Cambia de canal para ver las mismas notas redactadas para cada lugar, y pasa el cursor sobre un hábito para verlo en el borrador. Golem no publica por ti: tú apruebas y luego pegas. | Maquette illustrative de l’écran de rédaction ; les chiffres sont des exemples. Changez de canal pour voir les mêmes notes rédigées pour chaque endroit, et survolez une habitude pour la voir dans le brouillon. Golem ne publie pas à votre place : vous validez, puis vous collez. | 起草界面的示意图，数字仅为示例。切换渠道，看看同一份笔记为不同平台写成的草稿；把鼠标移到某个习惯上，就能在草稿里看到它。Golem 不会替你发布：你批准后自己粘贴。
The story, in nine plates | La historia, en nueve láminas | L’histoire, en neuf planches | 九幅插画里的故事
Turn the pages. | Pasa las páginas. | Tournez les pages. | 翻开书页。
The glass sees what Golem sees. | La lupa ve lo que ve Golem. | La loupe voit ce que voit Golem. | 放大镜看到的，就是 Golem 看到的。
Drag a corner to turn. Move the brass glass over a plate: 23 notes are hidden in them, the kind of small habits Golem looks for in your writing. | Arrastra una esquina para pasar la página. Mueve la lupa de latón sobre una lámina: hay 23 notas escondidas, el tipo de pequeños hábitos que Golem busca en tu escritura. | Faites glisser un coin pour tourner. Promenez la loupe en laiton sur une planche : 23 notes y sont cachées, le genre de petites habitudes que Golem cherche dans votre écriture. | 拖动书角即可翻页。把黄铜放大镜移到插画上：里面藏着 23 条笔记，正是 Golem 会在你的文字里寻找的那些小习惯。
the glass sees what Golem sees: 23 notes hide in these plates | la lupa ve lo que ve Golem: 23 notas se esconden en estas láminas | la loupe voit ce que voit Golem : 23 notes se cachent dans ces planches | 放大镜看到 Golem 所见：这些插画里藏着 23 条笔记
grab the corner and turn the page | agarra la esquina y pasa la página | attrapez le coin et tournez la page | 抓住书角，翻到下一页
begin | inicio | début | 开始
setup | preparación | préparation | 准备
drafts | borradores | brouillons | 草稿
test | prueba | test | 测试
yours | tuyo | à vous | 属于你
learns from your words | aprende de tus palabras | apprend de vos mots | 从你的文字中学习
the pen stays yours | la pluma sigue siendo tuya | la plume reste à vous | 笔始终在你手里
look closer | mira más de cerca | regardez de plus près | 凑近看看
The word | La palabra | Le mot | 那个字
Every golem in the old stories wakes when someone writes a word on it. Ours wakes on your words: the posts, newsletters and emails you already wrote. | En las viejas historias, todo gólem despierta cuando alguien escribe una palabra sobre él. El nuestro despierta con tus palabras: las publicaciones, newsletters y correos que ya escribiste. | Dans les vieilles histoires, chaque golem s’éveille quand quelqu’un écrit un mot sur lui. Le nôtre s’éveille avec vos mots : les posts, newsletters et e-mails que vous avez déjà écrits. | 古老故事里，每个魔像都在有人往它身上写下一个字时苏醒。我们的 Golem 因你的文字而醒来：那些你已经写过的帖子、通讯和邮件。
Glass | Lupa | Loupe | 放大镜
Put the glass away | Guardar la lupa | Ranger la loupe | 收起放大镜
Bring the glass back | Recuperar la lupa | Reprendre la loupe | 拿回放大镜
Hidden notes | Notas ocultas | Notes cachées | 隐藏笔记
Field notes | Cuaderno de campo | Carnet de terrain | 观察笔记
Drag the page to turn · the glass glows warmer near a hidden note | Arrastra la página para pasarla · la lupa brilla más cálida cerca de una nota oculta | Faites glisser la page pour tourner · la loupe rougeoie près d’une note cachée | 拖动页面翻页 · 靠近隐藏笔记时放大镜会变暖
Swipe the page to turn · the glass glows warmer near a hidden note | Desliza la página para pasarla · la lupa brilla más cálida cerca de una nota oculta | Balayez la page pour tourner · la loupe rougeoie près d’une note cachée | 滑动页面翻页 · 靠近隐藏笔记时放大镜会变暖
What Golem | Lo que Golem | Ce que Golem | Golem
measures | mide | mesure | 测量什么
Every note hidden in the plates is a real part of how Golem works: a habit it measures in your writing, or a rule it follows when drafting. Find them with the glass; each one lands here with what it means. | Cada nota escondida en las láminas es una parte real de cómo funciona Golem: un hábito que mide en tu escritura o una regla que sigue al redactar. Encuéntralas con la lupa; cada una aparece aquí con su significado. | Chaque note cachée dans les planches est une vraie partie du fonctionnement de Golem : une habitude qu’il mesure dans votre écriture, ou une règle qu’il suit en rédigeant. Trouvez-les avec la loupe ; chacune arrive ici avec ce qu’elle signifie. | 插画里藏着的每条笔记，都是 Golem 真实工作方式的一部分：要么是它在你文字中测量的习惯，要么是它起草时遵守的规则。用放大镜把它们找出来，每找到一条，就会连同含义出现在这里。
Found | Encontradas | Trouvées | 已找到
of | de | sur | /
Complete | Completo | Terminé | 全部找到
Nothing yet. Move the glass over a plate; notes glow when you’re close. | Nada todavía. Mueve la lupa sobre una lámina; las notas brillan cuando estás cerca. | Rien pour l’instant. Promenez la loupe sur une planche ; les notes s’illuminent quand vous êtes proche. | 还没有。把放大镜移到插画上，靠近时笔记会发光。
Still hidden | Aún ocultas | Encore cachées | 仍未找到
All of them. That’s Golem: measure the small habits, then write with them, and let you decide. | Todas. Eso es Golem: medir los pequeños hábitos, escribir con ellos y dejarte decidir. | Toutes. C’est ça, Golem : mesurer les petites habitudes, écrire avec, et vous laisser décider. | 全部找到了。这就是 Golem：测量那些小习惯，用它们来写，再由你决定。
Under the hood | Por dentro | Sous le capot | 幕后原理
How Golem learns a | Cómo aprende Golem una | Comment Golem apprend une | Golem 如何学会一种
voice | voz | voix | 声音
No personas and no tone sliders. Golem measures how you actually write, drafts inside those limits, and learns from every edit you make. | Sin personajes ni controles de tono. Golem mide cómo escribes de verdad, redacta dentro de esos límites y aprende de cada edición que haces. | Pas de personas ni de curseurs de ton. Golem mesure comment vous écrivez vraiment, rédige dans ces limites et apprend de chaque modification. | 没有人设，也没有语气滑块。Golem 测量你真实的写作方式，在这些边界内起草，并从你的每一次修改中学习。
Read | Leer | Lire | 阅读
Ten or more pieces you wrote yourself: posts, newsletters, emails. About 3,000 words is enough to start. | Diez o más textos escritos por ti: publicaciones, newsletters, correos. Unas 3.000 palabras bastan para empezar. | Dix textes ou plus écrits par vous : posts, newsletters, e-mails. Environ 3 000 mots suffisent pour commencer. | 十篇或更多你亲手写的文字：帖子、通讯、邮件。大约 3,000 词就够开始了。
Measure | Medir | Mesurer | 测量
Sentence length, openers, punctuation, vocabulary, sign-offs and the phrases you never use, written up as a style guide about you. | Longitud de frase, comienzos, puntuación, vocabulario, despedidas y las frases que nunca usas, recogidos en una guía de estilo sobre ti. | Longueur des phrases, attaques, ponctuation, vocabulaire, formules de fin et expressions que vous n’utilisez jamais, réunis dans un guide de style à votre image. | 句子长度、开头、标点、词汇、结尾语，以及你从不使用的说法，整理成一份关于你的风格指南。
Draft | Redactar | Rédiger | 起草
Your rough notes become two drafts, built from your samples and profile. Stock AI phrases are blocked. | Tus notas en bruto se convierten en dos borradores, basados en tus muestras y tu perfil. Las frases hechas de la IA quedan bloqueadas. | Vos notes brutes deviennent deux brouillons, construits à partir de vos échantillons et de votre profil. Les formules toutes faites de l’IA sont bloquées. | 你的粗略笔记变成两份草稿，依据你的样本和档案写成。AI 套话一律屏蔽。
Learn | Aprender | Apprendre | 学习
Every saved edit is kept as a pair: the draft, and what you actually wanted. Each pair shapes the next draft. | Cada edición guardada se conserva como un par: el borrador y lo que de verdad querías. Cada par moldea el siguiente borrador. | Chaque modification enregistrée est gardée comme une paire : le brouillon, et ce que vous vouliez vraiment. Chaque paire façonne le brouillon suivant. | 每次保存的修改都存为一对：草稿，以及你真正想要的版本。每一对都会塑造下一份草稿。
Train | Entrenar | Entraîner | 训练
The pairs fine-tune a model that is yours alone. Your words never shape anyone else’s drafts. | Los pares ajustan un modelo que es solo tuyo. Tus palabras nunca moldean los borradores de nadie más. | Les paires affinent un modèle qui n’appartient qu’à vous. Vos mots ne façonnent jamais les brouillons de quelqu’un d’autre. | 这些修改对会微调一个只属于你的模型。你的文字绝不会影响别人的草稿。
Sentence length, in words | Longitud de frase, en palabras | Longueur des phrases, en mots | 句子长度（词数）
Share of sentences in each length range. Illustrative data: one writer’s samples against a general assistant’s drafts. | Proporción de frases en cada rango de longitud. Datos ilustrativos: las muestras de una autora frente a los borradores de un asistente genérico. | Part des phrases dans chaque tranche de longueur. Données illustratives : les échantillons d’une autrice face aux brouillons d’un assistant généraliste. | 各长度区间的句子占比。示意数据：一位作者的样本与通用助手的草稿对比。
Maya’s samples · median 9 | Muestras de Maya · mediana 9 | Échantillons de Maya · médiane 9 | Maya 的样本 · 中位数 9
General assistant · median 17 | Asistente genérico · mediana 17 | Assistant généraliste · médiane 17 | 通用助手 · 中位数 17
Share of sentences by length, illustrative | Proporción de frases por longitud, ilustrativa | Part des phrases par longueur, illustratif | 按长度划分的句子占比（示意）
Words per sentence | Palabras por frase | Mots par phrase | 每句词数
Maya’s samples | Muestras de Maya | Échantillons de Maya | Maya 的样本
General assistant | Asistente genérico | Assistant généraliste | 通用助手
The one number | El único número | Le seul chiffre | 唯一的指标
Fool rate | Tasa de engaño | Taux de méprise | 骗过率
We judge Golem by how often people who know you pick its post as the real one. | Juzgamos a Golem por la frecuencia con que la gente que te conoce elige su publicación como la auténtica. | Nous jugeons Golem à la fréquence à laquelle vos proches prennent son post pour le vrai. | 我们这样评判 Golem：认识你的人有多常把它写的帖子当成真的。
always spotted | siempre detectado | toujours repéré | 总被识破
can’t tell: the target | no se distingue: el objetivo | impossible à distinguer : l’objectif | 分不出：目标
always fooled | siempre engañados | toujours trompés | 总被骗过
Who does what | Quién hace qué | Qui fait quoi | 分工
You decide what to say. | Tú decides qué decir. | Vous décidez quoi dire. | 说什么，由你决定。
Golem drafts how you’d say it. | Golem redacta cómo lo dirías. | Golem rédige comme vous le diriez. | 怎么说，由 Golem 照你的方式起草。
You keep the ideas, the judgment and the final word. Golem does the slow part in between. | Tú conservas las ideas, el criterio y la última palabra. Golem hace la parte lenta de en medio. | Vous gardez les idées, le jugement et le dernier mot. Golem fait la partie lente entre les deux. | 想法、判断和最终决定权都在你手里。中间费时的部分交给 Golem。
You | Tú | Vous | 你
notes, edits, approval | notas, ediciones, aprobación | notes, modifications, validation | 笔记、修改、批准
your rough notes | tus notas en bruto | vos notes brutes | 你的粗略笔记
your ideas | tus ideas | vos idées | 你的想法
your judgment | tu criterio | votre jugement | 你的判断
your edits | tus ediciones | vos modifications | 你的修改
your approval | tu aprobación | votre validation | 你的批准
your name on it | tu nombre en ello | votre nom dessus | 署你的名
your call on what goes out | tu decisión sobre qué se publica | votre décision sur ce qui part | 发什么由你定
↓ rough notes in · ↑ drafts back | ↓ entran notas en bruto · ↑ vuelven borradores | ↓ notes brutes à l’entrée · ↑ brouillons en retour | ↓ 交出粗略笔记 · ↑ 拿回草稿
measure, draft, learn | medir, redactar, aprender | mesurer, rédiger, apprendre | 测量、起草、学习
measures your voice | mide tu voz | mesure votre voix | 测量你的声音
writes your style guide | escribe tu guía de estilo | écrit votre guide de style | 撰写你的风格指南
drafts two versions | redacta dos versiones | rédige deux versions | 起草两个版本
blocks stock AI phrases | bloquea las frases hechas de la IA | bloque les formules toutes faites de l’IA | 屏蔽 AI 套话
learns from every edit | aprende de cada edición | apprend de chaque modification | 从每次修改中学习
trains a model only on you | entrena un modelo solo contigo | entraîne un modèle uniquement sur vous | 只用你的文字训练模型
checks itself with a blind test | se pone a prueba a ciegas | se vérifie par un test à l’aveugle | 用盲测检验自己
What people write with Golem | Lo que la gente escribe con Golem | Ce que les gens écrivent avec Golem | 人们用 Golem 写什么
Anything you’d normally write yourself, if you had the time. Pick who you are. | Cualquier cosa que escribirías tú mismo si tuvieras tiempo. Elige quién eres. | Tout ce que vous écririez vous-même si vous aviez le temps. Choisissez votre profil. | 任何你有时间就会亲自写的东西。选选你是谁。
Everyone | Todos | Tout le monde | 全部
Founders | Fundadores | Fondateurs | 创始人
Newsletter writers | Autores de newsletters | Auteurs de newsletters | 通讯作者
Operators | Operaciones | Opérationnels | 运营者
Students | Estudiantes | Étudiants | 学生
Monthly investor update | Informe mensual a inversores | Point mensuel aux investisseurs | 每月投资人简报
MRR 41k (+12%), hired 2, churn up, need intros to fintech CFOs | MRR 41k (+12%), 2 contratados, churn al alza, necesito contactos con CFOs de fintech | MRR 41k (+12 %), 2 recrues, churn en hausse, besoin d’intros vers des CFO fintech | MRR 4.1 万（+12%），招了 2 人，流失率上升，想认识金融科技 CFO
Good month, one bad number. Here’s both. | Buen mes, un número malo. Aquí van los dos. | Bon mois, un mauvais chiffre. Voici les deux. | 好的一个月，一个坏数字。两样都告诉你。
Thread | Hilo | Fil | 推文串
Launch thread | Hilo de lanzamiento | Fil de lancement | 发布推文串
v2 out today, 3x faster sync, free tier, thanks beta users | v2 sale hoy, sync 3x más rápido, plan gratis, gracias usuarios beta | v2 dispo aujourd’hui, sync 3x plus rapide, offre gratuite, merci aux bêta-testeurs | v2 今天上线，同步快 3 倍，有免费版，感谢内测用户
We rebuilt sync from scratch. It took six months and one very bad week. | Rehicimos la sincronización desde cero. Nos llevó seis meses y una semana muy mala. | Nous avons reconstruit la synchro de zéro. Il a fallu six mois et une très mauvaise semaine. | 我们从零重写了同步。花了六个月，外加非常糟糕的一周。
Hiring post | Oferta de empleo | Annonce de recrutement | 招聘帖
first designer, remote ok, messy early stage, real ownership | primer diseñador, remoto ok, etapa temprana caótica, responsabilidad real | premier designer, télétravail ok, début chaotique, vraie responsabilité | 首位设计师，可远程，早期很乱，真正担责
We’re hiring our first designer. Fair warning: nothing here is finished. | Buscamos a nuestro primer diseñador. Aviso: aquí nada está terminado. | Nous recrutons notre premier designer. Soyons honnêtes : rien n’est fini ici. | 我们在招第一位设计师。先说清楚：这里什么都还没做完。
This week’s issue from a page of notes | El número de esta semana a partir de una página de notas | Le numéro de la semaine à partir d’une page de notes | 用一页笔记写出本周这期
3 links, 1 hot take on pricing pages, reader q about churn | 3 enlaces, 1 opinión polémica sobre páginas de precios, pregunta de un lector sobre churn | 3 liens, 1 avis tranché sur les pages de prix, question d’un lecteur sur le churn | 3 个链接，1 个关于定价页的辣评，读者问流失率
Three things this week, and one opinion I’ll probably regret. | Tres cosas esta semana, y una opinión de la que probablemente me arrepentiré. | Trois choses cette semaine, et un avis que je regretterai sûrement. | 本周三件事，外加一个我大概会后悔的观点。
An issue turned into a thread | Un número convertido en hilo | Un numéro transformé en fil | 把一期通讯改成推文串
last issue: why roadmaps fail, keep my examples | último número: por qué fallan los roadmaps, mantén mis ejemplos | dernier numéro : pourquoi les roadmaps échouent, garder mes exemples | 上一期：路线图为何失败，保留我的例子
Most roadmaps are wish lists with dates on them. A thread on why. | La mayoría de los roadmaps son listas de deseos con fechas. Un hilo sobre por qué. | La plupart des roadmaps sont des listes de souhaits avec des dates. Un fil pour expliquer pourquoi. | 大多数路线图只是标了日期的愿望清单。一条推文串讲讲为什么。
Weekly team update | Informe semanal al equipo | Point hebdo à l’équipe | 每周团队周报
shipped onboarding v3, delayed billing, need design review thu | lanzado onboarding v3, facturación retrasada, revisión de diseño el jue | onboarding v3 livré, facturation retardée, revue design jeudi | 上线 onboarding v3，计费延期，周四需要设计评审
Onboarding v3 is live. Billing slipped a week, and that’s on planning. | El onboarding v3 ya está en marcha. La facturación se retrasó una semana, y eso es culpa de la planificación. | L’onboarding v3 est en ligne. La facturation a glissé d’une semaine, et c’est la faute de la planification. | Onboarding v3 已上线。计费晚了一周，这是规划的问题。
What we learned shipping it | Lo que aprendimos al lanzarlo | Ce que nous avons appris en le livrant | 上线后我们学到了什么
killed a feature after 2 weeks, data said no, team took it well | quitamos una función a las 2 semanas, los datos dijeron que no, el equipo lo llevó bien | fonctionnalité supprimée après 2 semaines, les données ont dit non, l’équipe l’a bien pris | 上线 2 周砍掉一个功能，数据说不行，团队接受得很好
We killed a feature two weeks after launch. Best call we made all quarter. | Quitamos una función dos semanas después de lanzarla. La mejor decisión de todo el trimestre. | Nous avons supprimé une fonctionnalité deux semaines après son lancement. Meilleure décision du trimestre. | 我们在上线两周后砍掉了一个功能。这是本季度最正确的决定。
Cold email to a hiring manager | Correo en frío a un responsable de contratación | E-mail à froid à un recruteur | 给招聘经理的陌生邮件
final year EE, built a battery model, love their BMS work, 15 min? | último año de Ing. Eléctrica, hice un modelo de batería, me encanta su trabajo en BMS, ¿15 min? | dernière année en génie électrique, modèle de batterie construit, j’adore leur travail sur les BMS, 15 min ? | 电气工程大四，做过电池模型，很喜欢他们的 BMS 工作，能聊 15 分钟吗？
I read your team’s write-up on cell balancing twice. One question about it. | Leí dos veces el artículo de tu equipo sobre el balanceo de celdas. Tengo una pregunta. | J’ai lu deux fois l’article de votre équipe sur l’équilibrage des cellules. Une question à ce sujet. | 你们团队那篇关于电芯均衡的文章我读了两遍。有一个问题想请教。
Project write-up | Resumen de proyecto | Compte rendu de projet | 项目总结
thesis done, 8 months, broke the rig twice, what I’d do differently | tesis terminada, 8 meses, rompí el banco de pruebas dos veces, qué haría distinto | thèse finie, 8 mois, banc d’essai cassé deux fois, ce que je ferais autrement | 论文完成，8 个月，弄坏两次测试台，哪些地方我会换种做法
Eight months, one thesis, two broken test rigs. What I’d do differently. | Ocho meses, una tesis, dos bancos de pruebas rotos. Lo que haría distinto. | Huit mois, une thèse, deux bancs d’essai cassés. Ce que je ferais autrement. | 八个月，一篇论文，两台弄坏的测试台。如果重来，我会怎么做。
Examples of the formats Golem drafts. Notes and lines written for this page. | Ejemplos de los formatos que redacta Golem. Notas y frases escritas para esta página. | Exemples des formats que rédige Golem. Notes et phrases écrites pour cette page. | Golem 可起草的格式示例。笔记和句子均为本页而写。
Before and after | Antes y después | Avant et après | 前后对比
Same notes. | Las mismas notas. | Les mêmes notes. | 同样的笔记。
Two different drafts. | Dos borradores distintos. | Deux brouillons différents. | 两份截然不同的草稿。
A general assistant fills the gaps with stock phrases. Golem fills them with yours: your openers, your sentence length, the things you’d never say. | Un asistente genérico rellena los huecos con frases hechas. Golem los rellena con las tuyas: tus comienzos, tu longitud de frase, lo que nunca dirías. | Un assistant généraliste comble les vides avec des formules toutes faites. Golem les comble avec les vôtres : vos attaques, votre longueur de phrase, ce que vous ne diriez jamais. | 通用助手用套话填补空白。Golem 用你的方式填：你的开头、你的句子长度、你绝不会说的话。
Input · Maya’s notes | Entrada · notas de Maya | Entrée · notes de Maya | 输入 · Maya 的笔记
6 flags | 6 alertas | 6 alertes | 6 处标记
LinkedIn post, first try | Publicación de LinkedIn, primer intento | Post LinkedIn, premier essai | LinkedIn 帖子，初稿
I’m thrilled to announce | ¡Estoy encantada de anunciar | Je suis ravie d’annoncer | 我很激动地宣布
that we’ve welcomed our first engineer to the team! | que hemos dado la bienvenida a nuestra primera ingeniera! | que nous avons accueilli notre première ingénieure dans l’équipe ! | 我们迎来了团队的第一位工程师！
Hiring was | Contratar fue | Recruter a été | 招聘是
a journey | todo un viaje | toute une aventure | 一段旅程
. Over four months, we navigated setbacks and learned | . Durante cuatro meses, sorteamos contratiempos y aprendimos | . Pendant quatre mois, nous avons surmonté des revers et tiré des | 。四个月里，我们克服了挫折，收获了
about what candidates truly value. | sobre lo que de verdad valoran los candidatos. | sur ce que les candidats apprécient vraiment. | ：候选人真正看重的是什么。
The key? Authenticity. | ¿La clave? La autenticidad. | La clé ? L’authenticité. | 关键是什么？真诚。
In today’s fast-paced landscape | En el entorno vertiginoso de hoy | Dans le paysage en constante évolution d’aujourd’hui | 在当今瞬息万变的环境中
, transparency | , la transparencia | , la transparence | ，透明度
is a game-changer | lo cambia todo | change la donne | 是颠覆性的
Stock opener, blocked by default | Comienzo trillado, bloqueado por defecto | Attaque toute faite, bloquée par défaut | 套话开头，默认屏蔽
Emoji Maya never uses | Emoji que Maya nunca usa | Emoji que Maya n’utilise jamais | Maya 从不用的表情
Vague noun instead of what happened | Sustantivo vago en lugar de lo que pasó | Nom vague au lieu de ce qui s’est passé | 用空泛名词代替实际发生的事
Generic lesson, no detail | Lección genérica, sin detalle | Leçon générique, sans détail | 泛泛的教训，没有细节
Filler scene-setting | Contexto de relleno | Mise en contexte de remplissage | 凑字数的铺垫
Buzzword | Palabra de moda | Mot à la mode | 流行词
Golem, in Maya’s voice | Golem, con la voz de Maya | Golem, avec la voix de Maya | Golem，用 Maya 的声音
Style match 91 | Coincidencia de estilo 91 | Correspondance de style 91 | 风格匹配 91
Same notes, her samples and profile | Mismas notas, sus muestras y su perfil | Mêmes notes, ses échantillons et son profil | 同样的笔记，她的样本和档案
Two offers fell through. One because I lowballed, one because I waited a week to reply. | Dos ofertas se cayeron. Una porque ofrecí demasiado poco, otra porque tardé una semana en responder. | Deux offres sont tombées à l’eau. L’une parce que j’ai proposé trop bas, l’autre parce que j’ai mis une semaine à répondre. | 两个 offer 黄了。一个是我开价太低，一个是我拖了一周才回复。
Both on me. | Las dos, culpa mía. | Les deux fois, ma faute. | 两次都怪我。
Opens with a plain fact, like her samples | Empieza con un hecho simple, como sus muestras | Commence par un fait simple, comme ses échantillons | 像她的样本一样，以平实的事实开头
Owns the mistake in three words | Asume el error en pocas palabras | Assume l’erreur en quelques mots | 一句话认错
Her colon habit; no semicolons | Su costumbre de usar dos puntos; nada de punto y coma | Son habitude des deux-points ; pas de points-virgules | 她爱用冒号；不用分号
Ends on a concrete detail, not a lesson | Termina con un detalle concreto, no con una lección | Finit sur un détail concret, pas sur une leçon | 以具体细节收尾，而不是讲道理
Words | Palabras | Mots | 词数
Emoji | Emoji | Emoji | 表情
Sample output written for this page. The stats row is measured live from the two drafts above; the style match is an example. | Resultado de ejemplo escrito para esta página. La fila de estadísticas se mide en vivo sobre los dos borradores de arriba (en su versión original en inglés); la coincidencia de estilo es un ejemplo. | Exemple écrit pour cette page. La ligne de statistiques est mesurée en direct sur les deux brouillons ci-dessus (dans leur version anglaise d’origine) ; la correspondance de style est un exemple. | 本页示例输出。统计数据实时取自上方两份草稿（按英文原文计算）；风格匹配分为示例。
The blind test | La prueba a ciegas | Le test à l’aveugle | 盲测
This is the test Golem users send to friends. Read both letters and pick the one you think the person really wrote. | Esta es la prueba que los usuarios de Golem envían a sus amigos. Lee las dos cartas y elige la que crees que escribió de verdad esa persona. | Voici le test que les utilisateurs de Golem envoient à leurs amis. Lisez les deux lettres et choisissez celle que la personne a vraiment écrite. | 这是 Golem 用户发给朋友的测试。读完两封信，选出你认为真正出自本人之手的那一封。
Founder, seed-stage fintech | Fundadora, fintech en fase semilla | Fondatrice, fintech en amorçage | 种子轮金融科技公司创始人
Writes a weekly newsletter on product | Escribe una newsletter semanal sobre producto | Écrit une newsletter hebdo sur le produit | 每周写一份产品通讯
We hired our first engineer last week. It took four months. | La semana pasada contratamos a nuestra primera ingeniera. Nos llevó cuatro meses. | La semaine dernière, nous avons recruté notre première ingénieure. Il a fallu quatre mois. | 上周我们招到了第一位工程师。花了四个月。
Two offers fell through. One because I lowballed, one because I waited a week to reply. Both on me. | Dos ofertas se cayeron. Una porque ofrecí demasiado poco, otra porque tardé una semana en responder. Las dos, culpa mía. | Deux offres sont tombées à l’eau. L’une parce que j’ai proposé trop bas, l’autre parce que j’ai mis une semaine à répondre. Les deux fois, ma faute. | 两个 offer 黄了。一个是我开价太低，一个是我拖了一周才回复。两次都怪我。
What finally worked: I stopped pitching the company and started describing the actual mess they’d walk into. The one who said yes told me it was the first honest pitch she’d heard. | Lo que al final funcionó: dejé de vender la empresa y empecé a describir el caos real en el que iban a entrar. La que dijo que sí me contó que era la primera presentación honesta que había oído. | Ce qui a fini par marcher : j’ai arrêté de vendre l’entreprise et j’ai commencé à décrire le vrai bazar dans lequel ils allaient arriver. Celle qui a dit oui m’a confié que c’était le premier pitch honnête qu’elle entendait. | 最后奏效的是：我不再推销公司，而是开始描述他们将要接手的真实烂摊子。答应加入的那位告诉我，这是她听过的第一个坦诚的介绍。
Four months. That’s how long it took to hire our first engineer, and it closed last week. | Cuatro meses. Eso es lo que tardamos en contratar a nuestra primera ingeniera, y se cerró la semana pasada. | Quatre mois. C’est le temps qu’il a fallu pour recruter notre première ingénieure, et c’est bouclé depuis la semaine dernière. | 四个月。这就是我们招到第一位工程师所花的时间，上周终于敲定。
I lost two candidates on the way. One I underpaid. The other I left hanging for a week. My fault, both times. | Perdí a dos candidatos por el camino. A uno le ofrecí poco. Al otro lo dejé esperando una semana. Culpa mía, las dos veces. | J’ai perdu deux candidats en route. L’un, je l’ai sous-payé. L’autre, je l’ai laissé attendre une semaine. Ma faute, les deux fois. | 途中我丢了两位候选人。一位我给的钱太少，另一位我晾了一周。两次都是我的错。
What changed it: I quit selling the dream and showed people the real chaos. Our new hire said it was the only pitch that didn’t sound rehearsed. | Lo que lo cambió: dejé de vender el sueño y enseñé el caos real. Nuestra nueva incorporación dijo que fue la única presentación que no sonaba ensayada. | Ce qui a tout changé : j’ai arrêté de vendre du rêve et j’ai montré le vrai chaos. Notre nouvelle recrue m’a dit que c’était le seul pitch qui ne sonnait pas répété. | 转折点是：我不再兜售梦想，而是让大家看真实的混乱。新同事说，这是唯一一个听起来不像排练过的介绍。
Hot take, but most roadmaps are wish lists with dates on them. | Opinión polémica, pero la mayoría de los roadmaps son listas de deseos con fechas. | Avis tranché, mais la plupart des roadmaps sont des listes de souhaits avec des dates. | 说句辣评：大多数路线图只是标了日期的愿望清单。
I’ve shipped maybe 40% of what I’ve ever put on one. The rest died quietly in a Q3 column. | He lanzado quizá el 40 % de lo que he puesto en uno. El resto murió en silencio en una columna del Q3. | J’ai livré peut-être 40 % de ce que j’y ai mis. Le reste est mort en silence dans une colonne du T3. | 我放进路线图的东西，大概只交付了 40%。剩下的都悄悄死在了第三季度那一栏。
These days I write three things: what we’re building now, what we’re not building, and why. People argue with the second list way more. That’s the useful part. | Ahora escribo tres cosas: lo que construimos ahora, lo que no construimos y por qué. La gente discute mucho más la segunda lista. Esa es la parte útil. | Aujourd’hui j’écris trois choses : ce qu’on construit maintenant, ce qu’on ne construit pas, et pourquoi. Les gens discutent bien plus la deuxième liste. C’est la partie utile. | 现在我只写三样：正在做什么，不做什么，以及为什么。大家对第二份清单争论得多得多。那才是有用的部分。
Unpopular opinion: a roadmap is usually a wish list someone put dates on. | Opinión impopular: un roadmap suele ser una lista de deseos a la que alguien le puso fechas. | Avis impopulaire : une roadmap, c’est souvent une liste de souhaits sur laquelle on a mis des dates. | 不受欢迎的观点：路线图通常只是有人标了日期的愿望清单。
Looking back, I’ve shipped maybe 40% of anything I’ve put on one. The rest quietly died somewhere in Q3. | Mirando atrás, habré lanzado quizá el 40 % de lo que he puesto en uno. El resto murió en silencio en algún punto del Q3. | Avec le recul, j’ai livré peut-être 40 % de ce que j’y ai mis. Le reste est mort en silence quelque part au T3. | 回头看，我放进去的东西大概只交付了 40%。其余的都在第三季度某处悄然消失。
Now I only write three lists. Building now, not building, and why. The “not building” list gets argued with the most, and honestly that’s where the value is. | Ahora solo escribo tres listas. Lo que construimos, lo que no y por qué. La lista de “no construimos” es la que más se discute, y sinceramente ahí está el valor. | Maintenant je n’écris que trois listes. En cours, pas prévu, et pourquoi. La liste « pas prévu » est la plus discutée, et honnêtement, c’est là qu’est la valeur. | 现在我只写三份清单：在做的、不做的、以及原因。“不做”那份最常被争论，说实话，价值就在那里。
Golem wrote this | Lo escribió Golem | Golem a écrit ceci | 这是 Golem 写的
You spotted it. | ¡Lo detectaste! | Bien vu ! | 你识破了。
Golem fooled you. | Golem te engañó. | Golem vous a eu. | Golem 骗过了你。
Make your guess. Answers stay on this page. | Haz tu apuesta. Las respuestas se quedan en esta página. | Faites votre choix. Les réponses restent sur cette page. | 猜猜看。答案只留在本页。
50%, can’t tell | 50 %, no se distingue | 50 %, impossible à distinguer | 50%，分不出
you | tú | vous | 你
Next pair of letters | Siguiente par de cartas | Paire de lettres suivante | 下一组信
Sample pairs written for this page. Real tests use your own writing. | Pares de ejemplo escritos para esta página. Las pruebas reales usan tus propios textos. | Paires d’exemple écrites pour cette page. Les vrais tests utilisent vos propres textes. | 本页示例信件。真实测试使用你自己的文字。
first day awake | primer día despierto | premier jour éveillé | 醒来的第一天
About | Acerca de | À propos | 关于
Golem is an AI writing tool that learns one person’s voice. You give it writing you’ve already done and a few rough notes; it drafts posts, threads, newsletters and emails that read like you wrote them, and it gets closer every time you edit. | Golem es una herramienta de escritura con IA que aprende la voz de una persona. Le das textos que ya escribiste y unas notas en bruto; redacta publicaciones, hilos, newsletters y correos que parecen escritos por ti, y se acerca más cada vez que editas. | Golem est un outil d’écriture IA qui apprend la voix d’une personne. Vous lui donnez des textes déjà écrits et quelques notes brutes ; il rédige des posts, fils, newsletters et e-mails qu’on croirait de vous, et s’en rapproche à chaque modification. | Golem 是一款学习一个人声音的 AI 写作工具。你给它你写过的文字和几条粗略笔记，它就能起草读起来像你亲手写的帖子、推文串、通讯和邮件，而且你每改一次，它就更像你一分。
We judge it by one number: how often people who know you pick the wrong post. If that number isn’t close to half, we keep working. | Lo juzgamos por un solo número: con qué frecuencia la gente que te conoce elige la publicación equivocada. Si ese número no se acerca a la mitad, seguimos trabajando. | Nous le jugeons sur un seul chiffre : la fréquence à laquelle vos proches choisissent le mauvais post. Si ce chiffre n’approche pas la moitié, nous continuons à travailler. | 我们只用一个数字评判它：认识你的人有多常选错帖子。如果这个数字不接近一半，我们就继续改进。
The golem in the old stories woke when someone wrote a word on its forehead. Ours wakes on yours. | El gólem de las viejas historias despertaba cuando alguien escribía una palabra en su frente. El nuestro despierta con las tuyas. | Le golem des vieilles histoires s’éveillait quand on écrivait un mot sur son front. Le nôtre s’éveille avec les vôtres. | 古老故事里的魔像，在有人往它额头写下一个字时苏醒。我们的，因你的文字而醒。
Promises | Promesas | Promesses | 承诺
Three things we won’t | Tres cosas en las que no | Trois choses sur lesquelles nous ne | 三件我们绝不
bend | cederemos | céderons | 让步
on | jamás | jamais | 的事
You approve every post | Tú apruebas cada publicación | Vous validez chaque post | 每条帖子都由你批准
Golem never publishes for you. It drafts, you decide. Nothing goes out under your name that you haven’t read. | Golem nunca publica por ti. Él redacta, tú decides. Nada sale con tu nombre sin que lo hayas leído. | Golem ne publie jamais à votre place. Il rédige, vous décidez. Rien ne part sous votre nom sans que vous l’ayez lu. | Golem 从不替你发布。它起草，你决定。任何署你名字的内容，都必须先经过你阅读。
Your words stay yours | Tus palabras siguen siendo tuyas | Vos mots restent les vôtres | 你的文字始终属于你
Your samples and edits shape your voice only. They are never pooled into anyone else’s drafts. | Tus muestras y ediciones solo moldean tu voz. Nunca se mezclan en los borradores de nadie más. | Vos échantillons et modifications ne façonnent que votre voix. Ils ne sont jamais mis en commun dans les brouillons de quelqu’un d’autre. | 你的样本和修改只用来塑造你的声音，绝不会混入别人的草稿。
Judged by one number | Juzgado por un solo número | Jugé sur un seul chiffre | 只用一个数字评判
How often people who know you pick the wrong post. If that number isn’t close to half, we keep working. | Con qué frecuencia la gente que te conoce elige la publicación equivocada. Si ese número no se acerca a la mitad, seguimos trabajando. | La fréquence à laquelle vos proches choisissent le mauvais post. Si ce chiffre n’approche pas la moitié, nous continuons à travailler. | 认识你的人有多常选错帖子。如果这个数字不接近一半，我们就继续改进。
The team | El equipo | L’équipe | 团队
Why we’re building Golem | Por qué construimos Golem | Pourquoi nous construisons Golem | 我们为什么做 Golem
Founder | Fundador | Fondateur | 创始人
Hi, I’m Arjun. | Hola, soy Arjun. | Bonjour, je suis Arjun. | 你好，我是 Arjun。
AI made writing cheap, and made everyone sound the same: the same openers, the same “thrilled to announce”. Readers notice, and stop trusting what they read. | La IA abarató la escritura e hizo que todos sonaran igual: los mismos comienzos, el mismo “encantados de anunciar”. Los lectores lo notan y dejan de confiar en lo que leen. | L’IA a rendu l’écriture bon marché et fait sonner tout le monde pareil : les mêmes attaques, le même « ravis d’annoncer ». Les lecteurs le remarquent et cessent de croire ce qu’ils lisent. | AI 让写作变得廉价，也让每个人听起来都一样：同样的开头，同样的“激动地宣布”。读者察觉到了，便不再信任他们读到的内容。
Golem writes | Golem, en cambio, escribe | Golem, lui, écrit | Golem 写的是
em>yours | a tu manera | à votre façon | 你的声音
instead: measured from what you’ve already written, tested on people who know you, and never posted without your approval. | — a partir de lo que ya has escrito, probado con gente que te conoce y nunca publicado sin tu aprobación. | : mesuré à partir de ce que vous avez déjà écrit, testé auprès de vos proches, et jamais publié sans votre accord. | ：从你已写过的内容中测量，经认识你的人检验，未经你批准绝不发布。
We believe your voice should scale without being replaced. | Creemos que tu voz debe poder crecer sin ser reemplazada. | Nous pensons que votre voix doit pouvoir porter plus loin sans être remplacée. | 我们相信，你的声音应该能被放大，而不是被取代。
Book a call with Arjun | Reserva una llamada con Arjun | Réserver un appel avec Arjun | 预约与 Arjun 通话
The private beta | La beta privada | La bêta privée | 内测
What joining looks like | Cómo es unirse | À quoi ressemble l’inscription | 加入后是什么样
We’re onboarding founders and newsletter writers first, a few at a time, so each voice gets proper attention. | Primero damos acceso a fundadores y autores de newsletters, pocos a la vez, para que cada voz reciba la atención que merece. | Nous accueillons d’abord les fondateurs et les auteurs de newsletters, quelques-uns à la fois, pour que chaque voix reçoive l’attention qu’elle mérite. | 我们优先接纳创始人和通讯作者，每次只接几位，确保每种声音都得到足够关注。
Who it’s for | Para quién es | Pour qui | 适合谁
Founders who post about their company | Fundadores que publican sobre su empresa | Les fondateurs qui publient sur leur entreprise | 会发帖介绍自己公司的创始人
Newsletter writers on a weekly schedule | Autores de newsletters semanales | Les auteurs de newsletters hebdomadaires | 每周更新的通讯作者
Anyone with 3,000+ words of their own writing | Cualquiera con más de 3.000 palabras escritas por sí mismo | Toute personne ayant écrit plus de 3 000 mots | 任何自己写过 3,000 词以上的人
What you get | Qué recibes | Ce que vous obtenez | 你会得到
Your voice profile and style guide | Tu perfil de voz y guía de estilo | Votre profil de voix et guide de style | 你的声音档案和风格指南
Two drafts per set of notes | Dos borradores por cada conjunto de notas | Deux brouillons par série de notes | 每份笔记两份草稿
Posts, threads, newsletters and emails | Publicaciones, hilos, newsletters y correos | Posts, fils, newsletters et e-mails | 帖子、推文串、通讯和邮件
A blind-test link to send friends | Un enlace de prueba a ciegas para enviar a amigos | Un lien de test à l’aveugle à envoyer à vos amis | 可发给朋友的盲测链接
A model fine-tuned on your edits | Un modelo ajustado con tus ediciones | Un modèle affiné sur vos modifications | 用你的修改微调的模型
What it costs | Cuánto cuesta | Combien ça coûte | 费用
Free | Gratis | Gratuit | 免费
during the private beta. We’ll tell you about pricing well before the beta ends, and nothing is charged without your say. | durante la beta privada. Te informaremos de los precios mucho antes de que acabe la beta, y no se cobra nada sin tu permiso. | pendant la bêta privée. Nous vous parlerons des prix bien avant la fin de la bêta, et rien n’est facturé sans votre accord. | ，仅限内测期间。我们会在内测结束前尽早公布定价，未经你同意不会收取任何费用。
How is this different from asking ChatGPT to “write like me”? | ¿En qué se diferencia de pedirle a ChatGPT que “escriba como yo”? | En quoi est-ce différent de demander à ChatGPT d’« écrire comme moi » ? | 这和让 ChatGPT“模仿我的文风”有什么不同？
A prompt describes a voice in a few adjectives. Golem measures yours from real samples, blocks the phrases you’d never use, learns from every edit, and trains a model only on your writing. Then it checks itself with a blind test. | Un prompt describe una voz con unos pocos adjetivos. Golem mide la tuya a partir de muestras reales, bloquea las frases que nunca usarías, aprende de cada edición y entrena un modelo solo con tus textos. Después se pone a prueba a ciegas. | Un prompt décrit une voix en quelques adjectifs. Golem mesure la vôtre à partir de vrais échantillons, bloque les expressions que vous n’utiliseriez jamais, apprend de chaque modification et entraîne un modèle uniquement sur vos textes. Puis il se vérifie par un test à l’aveugle. | 提示词只能用几个形容词描述一种声音。Golem 从真实样本中测量你的声音，屏蔽你绝不会用的说法，从每次修改中学习，并只用你的文字训练模型。最后，它还会用盲测检验自己。
Does Golem ever post for me? | ¿Golem publica alguna vez por mí? | Golem publie-t-il parfois à ma place ? | Golem 会替我发布吗？
No. It drafts, you decide. Nothing goes out under your name that you haven’t read. | No. Él redacta, tú decides. Nada sale con tu nombre sin que lo hayas leído. | Non. Il rédige, vous décidez. Rien ne part sous votre nom sans que vous l’ayez lu. | 不会。它起草，你决定。任何署你名字的内容，都必须先经过你阅读。
Is my writing used for anyone else? | ¿Se usan mis textos para alguien más? | Mes textes servent-ils à quelqu’un d’autre ? | 我的文字会被用于别人吗？
No. Your samples and edits shape your voice only. They are never pooled into anyone else’s drafts. | No. Tus muestras y ediciones solo moldean tu voz. Nunca se mezclan en los borradores de nadie más. | Non. Vos échantillons et modifications ne façonnent que votre voix. Ils ne sont jamais mis en commun dans les brouillons de quelqu’un d’autre. | 不会。你的样本和修改只用来塑造你的声音，绝不会混入别人的草稿。
What do I need to start? | ¿Qué necesito para empezar? | De quoi ai-je besoin pour commencer ? | 开始需要准备什么？
Ten or more pieces you wrote yourself, about 3,000 words in all. Posts, newsletters and emails all count. | Diez o más textos escritos por ti, unas 3.000 palabras en total. Publicaciones, newsletters y correos cuentan. | Dix textes ou plus écrits par vous, environ 3 000 mots au total. Posts, newsletters et e-mails comptent tous. | 十篇或更多你亲手写的文字，总共约 3,000 词。帖子、通讯和邮件都算。
How do you know it sounds like me? | ¿Cómo sabéis que suena como yo? | Comment savez-vous que ça sonne comme moi ? | 你们怎么知道它像我？
The blind test. Friends see one of your real posts next to Golem’s rewrite of it from notes alone, and guess which is yours. When they pick wrong about half the time, they can’t tell. | La prueba a ciegas. Tus amigos ven una de tus publicaciones reales junto a la versión que Golem reescribió solo a partir de notas, y adivinan cuál es la tuya. Cuando fallan la mitad de las veces, es que no notan la diferencia. | Le test à l’aveugle. Vos amis voient un de vos vrais posts à côté de sa réécriture par Golem à partir de notes seules, et devinent lequel est le vôtre. Quand ils se trompent environ une fois sur deux, ils ne font pas la différence. | 盲测。朋友会看到你的一篇真实帖子，以及 Golem 仅凭笔记重写的版本，然后猜哪篇是你的。当他们大约一半时候猜错，就说明分不出来了。
GOLEM · PRIVATE BETA · 2026 · | GOLEM · BETA PRIVADA · 2026 · | GOLEM · BÊTA PRIVÉE · 2026 · | GOLEM · 内测 · 2026 ·
Request access | Solicitar acceso | Demander l’accès | 申请加入
Tired of sounding like everyone else’s AI? We’d like to read you. | ¿Cansado de sonar como la IA de todos los demás? Queremos leerte. | Fatigué de sonner comme l’IA de tout le monde ? Nous aimerions vous lire. | 厌倦了听起来和别人的 AI 一模一样？我们想读读你。
Golem is in private beta, onboarding founders and newsletter writers first. | Golem está en beta privada y da acceso primero a fundadores y autores de newsletters. | Golem est en bêta privée et accueille d’abord les fondateurs et les auteurs de newsletters. | Golem 正在内测，优先接纳创始人和通讯作者。
Sending… | Enviando… | Envoi… | 发送中…
That didn’t go through. Try again, or | No se ha enviado. Inténtalo de nuevo o | Ça n’est pas passé. Réessayez, ou | 没有提交成功。请重试，或
use the sign-up form | usa el formulario de registro | utilisez le formulaire d’inscription | 使用报名表
Privacy | Privacidad | Confidentialité | 隐私
Terms | Términos | Conditions | 条款
Home | Inicio | Accueil | 首页
Golem: following | Golem: te sigue | Golem : vous suit | Golem：跟随中
Golem: resting | Golem: descansa | Golem : au repos | Golem：休息中
Hello. I’m Golem. I’ll stay out of your way. | Hola. Soy Golem. No te molestaré. | Bonjour. Je suis Golem. Je ne vous dérangerai pas. | 你好，我是 Golem。我不会打扰你。
Hello. | Hola. | Bonjour. | 你好。
Still here. | Sigo aquí. | Toujours là. | 我还在。
Just reading. | Solo leyendo. | Je lis, c’est tout. | 只是在看书。
The glass finds notes I left in the plates. | La lupa encuentra las notas que dejé en las láminas. | La loupe trouve les notes que j’ai laissées dans les planches. | 放大镜能找到我留在插画里的笔记。
Read both closely. One of them is mine. | Lee las dos con atención. Una de ellas es mía. | Lisez les deux attentivement. L’une d’elles est de moi. | 仔细读读这两封。其中一封是我写的。
All 23. You’d make a decent golem. | Las 23. Serías un gólem decente. | Les 23. Vous feriez un golem honorable. | 23 条全齐了。你会是个不错的魔像。
Good eye. | Buen ojo. | Bon œil. | 好眼力。
That’s the sort of thing I look for. | Ese es el tipo de cosa que busco. | C’est exactement ce genre de chose que je cherche. | 这正是我会留意的东西。
Noted. | Anotado. | Noté. | 记下了。
Correct. Harder than it looks. | Correcto. Más difícil de lo que parece. | Exact. Plus difficile qu’il n’y paraît. | 答对了。比看起来难吧。
That one was mine. | Esa era mía. | Celle-là était de moi. | 那封是我写的。
Thank you. | Gracias. | Merci. | 谢谢。
Golem, back to top | Golem, volver arriba | Golem, retour en haut | Golem，返回顶部
Sections | Secciones | Sections | 栏目
Switch to dark mode | Cambiar a modo oscuro | Passer en mode sombre | 切换到深色模式
Switch to light mode | Cambiar a modo claro | Passer en mode clair | 切换到浅色模式
The drafting screen | La pantalla de redacción | L’écran de rédaction | 起草界面
Where it will be posted | Dónde se publicará | Où ce sera publié | 发布到哪里
Drafts | Borradores | Brouillons | 草稿
Draft text | Texto del borrador | Texte du brouillon | 草稿正文
Drafts formatted for LinkedIn, X, Gmail, Outlook, Substack, Medium, Ghost, beehiiv, Threads, Bluesky, WordPress, Mailchimp, Notion and Slack | Borradores con formato para LinkedIn, X, Gmail, Outlook, Substack, Medium, Ghost, beehiiv, Threads, Bluesky, WordPress, Mailchimp, Notion y Slack | Brouillons au format de LinkedIn, X, Gmail, Outlook, Substack, Medium, Ghost, beehiiv, Threads, Bluesky, WordPress, Mailchimp, Notion et Slack | 适配 LinkedIn、X、Gmail、Outlook、Substack、Medium、Ghost、beehiiv、Threads、Bluesky、WordPress、Mailchimp、Notion 和 Slack 的草稿
Previous plate | Lámina anterior | Planche précédente | 上一幅
Chapters | Capítulos | Chapitres | 章节
Sketchbook. Left and right arrow keys turn the page. | Cuaderno de bocetos. Las flechas izquierda y derecha pasan la página. | Carnet de croquis. Les flèches gauche et droite tournent la page. | 速写本。用左右方向键翻页。
Magnifying glass. Arrow keys move it across the page; it reveals hidden notes. | Lupa. Las flechas la mueven por la página; revela notas ocultas. | Loupe. Les flèches la déplacent sur la page ; elle révèle des notes cachées. | 放大镜。用方向键在页面上移动它，它会显出隐藏的笔记。
Next plate | Lámina siguiente | Planche suivante | 下一幅
Glass magnification | Aumento de la lupa | Grossissement de la loupe | 放大倍数
Less magnification | Menos aumento | Moins de grossissement | 缩小
More magnification | Más aumento | Plus de grossissement | 放大
All plates | Todas las láminas | Toutes les planches | 全部插画
Show use cases for | Mostrar casos de uso para | Afficher les cas d’usage pour | 查看使用场景：
Measured on the two drafts above | Medido sobre los dos borradores de arriba | Mesuré sur les deux brouillons ci-dessus | 基于上方两份草稿测量
No guesses yet | Aún no hay respuestas | Pas encore de réponse | 还没有猜测
Close-up of the clay golem from plate one, its forehead mark glowing | Primer plano del gólem de arcilla de la primera lámina, con la marca de la frente brillando | Gros plan du golem d’argile de la première planche, la marque de son front brillant | 第一幅插画中泥土魔像的特写，额头印记在发光
Watercolor sketch of Arjun Singh, smiling, in a light collared shirt | Boceto en acuarela de Arjun Singh, sonriendo, con una camisa clara de cuello | Croquis à l’aquarelle d’Arjun Singh, souriant, en chemise claire à col | Arjun Singh 的水彩速写，面带微笑，穿着浅色衬衫
you@company.com | tu@empresa.com | vous@entreprise.com | you@company.com
Back to top | Volver arriba | Retour en haut | 返回顶部
Golem home | Inicio de Golem | Accueil Golem | Golem 首页
Site | Sitio | Site | 网站
Our first engineer started last week. | Nuestra primera ingeniera empezó la semana pasada. | Notre première ingénieure a commencé la semaine dernière. | 我们的第一位工程师上周入职了。
Four months, start to finish. | Cuatro meses, de principio a fin. | Quatre mois, du début à la fin. | 从头到尾四个月。
I lost two candidates on the way. One I underpaid. The other I left waiting a week. My fault, both times. | Perdí a dos candidatos por el camino. A uno le ofrecí poco. Al otro lo hice esperar una semana. Culpa mía, las dos veces. | J’ai perdu deux candidats en route. L’un, je l’ai sous-payé. L’autre, je l’ai fait attendre une semaine. Ma faute, les deux fois. | 途中我丢了两位候选人。一位我给的钱太少，另一位我让人等了一周。两次都是我的错。
What changed: | Lo que cambió: | Ce qui a changé : | 改变在于：
I quit selling the dream and showed people | dejé de vender el sueño y enseñé | j’ai arrêté de vendre du rêve et j’ai montré | 我不再兜售梦想，而是让大家看到
the real backlog, bugs and all | el backlog real, con bugs y todo | le vrai backlog, bugs compris | 真实的待办清单，连同所有 bug
Thread, 3 posts | Hilo, 3 publicaciones | Fil, 3 posts | 推文串，3 条
≤ 280 characters each | ≤ 280 caracteres cada una | ≤ 280 caractères chacun | 每条 ≤ 280 字符
We hired our first engineer. | Contratamos a nuestra primera ingeniera. | Nous avons recruté notre première ingénieure. | 我们招到了第一位工程师。
I lowballed one. I left the other waiting a week. Both on me. | A una le ofrecí poco. A la otra la hice esperar una semana. Las dos, culpa mía. | J’ai proposé trop bas à l’une. J’ai fait attendre l’autre une semaine. Les deux fois, ma faute. | 一个我开价太低，另一个我让人等了一周。两次都怪我。
What worked: | Lo que funcionó: | Ce qui a marché : | 奏效的是：
showing candidates | enseñar a los candidatos | montrer aux candidats | 让候选人看到
First engineer: hired. | Primera ingeniera: contratada. | Première ingénieure : recrutée. | 第一位工程师：已招到。
Four months. | Cuatro meses. | Quatre mois. | 四个月。
Two offers lost on the way, both my fault. | Dos ofertas perdidas por el camino, las dos por mi culpa. | Deux offres perdues en route, les deux par ma faute. | 途中丢了两个 offer，都是我的错。
The fix: | La solución: | La solution : | 解决办法：
stop pitching. Show | deja de vender. Enseña | arrêtez de vendre. Montrez | 别再推销。展示
Investor update | Informe a inversores | Point investisseurs | 投资人简报
Email update | Actualización por correo | Point par e-mail | 邮件简报
~90 words | ~90 palabras | ~90 mots | 约 90 词
Subject: First engineer hired | Asunto: Primera ingeniera contratada | Objet : Première ingénieure recrutée | 主题：第一位工程师已到岗
Hi all, | Hola a todos: | Bonjour à tous, | 大家好：
We hired our first engineer this week. | Esta semana contratamos a nuestra primera ingeniera. | Cette semaine, nous avons recruté notre première ingénieure. | 本周我们招到了第一位工程师。
Two offers fell through on the way: I lowballed one and was slow on the other. Both on me. | Por el camino se cayeron dos ofertas: en una ofrecí poco y en la otra fui lenta. Las dos, culpa mía. | Deux offres sont tombées à l’eau en route : j’ai proposé trop bas pour l’une et j’ai été lente pour l’autre. Les deux fois, ma faute. | 途中黄了两个 offer：一个我开价太低，另一个我回复太慢。两次都怪我。
What worked in the end: | Lo que funcionó al final: | Ce qui a marché au final : | 最终奏效的是：
being straight about | ser clara sobre | être franche sur | 坦白说明
the backlog they’d inherit | el backlog que iban a heredar | le backlog dont ils hériteraient | 他们将接手的待办清单
Subject: Hiring: one down | Asunto: Contratación: una hecha | Objet : Recrutement : un de fait | 主题：招聘：搞定一个
Quick one: our first engineer starts Monday. | Rápido: nuestra primera ingeniera empieza el lunes. | En bref : notre première ingénieure commence lundi. | 简单说一下：我们的第一位工程师周一入职。
Four months to get here. | Cuatro meses para llegar aquí. | Quatre mois pour en arriver là. | 走到这一步用了四个月。
I cost us two candidates. Low offer, slow reply. | Por mi culpa perdimos a dos candidatos. Oferta baja, respuesta lenta. | Je nous ai fait perdre deux candidats. Offre basse, réponse lente. | 我让我们丢了两位候选人。开价低，回复慢。
Lesson: | Lección: | Leçon : | 教训：
show | enseña | montrez | 展示
the real codebase early | el código real desde el principio | le vrai code dès le début | 真实的代码库，越早越好
Blog post | Entrada de blog | Article de blog | 博客文章
Blog post (intro) | Entrada de blog (intro) | Article de blog (intro) | 博客文章（开头）
~600 words | ~600 palabras | ~600 mots | 约 600 词
How we hired our first engineer | Cómo contratamos a nuestra primera ingeniera | Comment nous avons recruté notre première ingénieure | 我们如何招到第一位工程师
It took four months to hire our first engineer. | Tardamos cuatro meses en contratar a nuestra primera ingeniera. | Il nous a fallu quatre mois pour recruter notre première ingénieure. | 招到第一位工程师，我们花了四个月。
Longer than I planned. | Más de lo que había previsto. | Plus longtemps que prévu. | 比我计划的要久。
Two offers fell through, and both were my fault: one offer was too low, and I sat on the other for a week. | Se cayeron dos ofertas, y las dos por mi culpa: una era demasiado baja y la otra la dejé parada una semana. | Deux offres sont tombées à l’eau, et c’était ma faute les deux fois : l’une était trop basse, et j’ai laissé traîner l’autre une semaine. | 两个 offer 黄了，都是我的错：一个开价太低，另一个我压了一周。
This is what changed: | Esto es lo que cambió: | Voici ce qui a changé : | 改变在于：
I stopped pitching a vision and started showing | dejé de vender una visión y empecé a enseñar | j’ai arrêté de vendre une vision et j’ai commencé à montrer | 我不再推销愿景，而是开始展示
Two offers I blew, and the one that worked | Dos ofertas que eché a perder, y la que funcionó | Deux offres ratées, et celle qui a marché | 两个搞砸的 offer，和一个成功的
Getting there took four months. | Llegar hasta aquí llevó cuatro meses. | Y arriver a pris quatre mois. | 走到这一步花了四个月。
I made two mistakes I’d rather you didn’t repeat. | Cometí dos errores que preferiría que no repitieras. | J’ai fait deux erreurs que je préférerais vous voir éviter. | 我犯了两个错，希望你别重蹈覆辙。
The short version: | La versión corta: | La version courte : | 简单来说：
show candidates | enseña a los candidatos | montrez aux candidats | 给候选人看
Newsletter issue | Número de newsletter | Numéro de newsletter | 一期通讯
Newsletter section | Sección de newsletter | Rubrique de newsletter | 通讯栏目
~150 words | ~150 palabras | ~150 mots | 约 150 词
This week | Esta semana | Cette semaine | 本周
Four months, two lost offers, one hire. | Cuatro meses, dos ofertas perdidas, una contratación. | Quatre mois, deux offres perdues, une recrue. | 四个月，丢了两个 offer，招到一个人。
Both lost offers were on me: a low number and a slow reply. | Las dos ofertas perdidas fueron culpa mía: una cifra baja y una respuesta lenta. | Les deux offres perdues, c’était ma faute : un chiffre bas et une réponse lente. | 丢掉的两个 offer 都怪我：开价低，回复慢。
walking candidates through | recorrer con los candidatos | parcourir avec les candidats | 带候选人过一遍
the actual backlog | el backlog real | le vrai backlog | 真实的待办清单
More on what they’re building next week. | La semana que viene, más sobre lo que están construyendo. | La semaine prochaine, plus de détails sur ce qu’ils construisent. | 下周再聊他们在做什么。
Hiring, finally | Por fin, contratación | Enfin, un recrutement | 终于招到人了
Our first engineer is in. | Nuestra primera ingeniera ya está dentro. | Notre première ingénieure est arrivée. | 我们的第一位工程师到岗了。
I fumbled two offers before this one. | Eché a perder dos ofertas antes de esta. | J’ai raté deux offres avant celle-ci. | 在这之前我搞砸了两个 offer。
The trick, if there is one: | El truco, si es que hay uno: | L’astuce, s’il y en a une : | 如果说有什么诀窍：
the mess, not the dream | el caos, no el sueño | le bazar, pas le rêve | 烂摊子，而不是梦想
Beginnings | Comienzos | Commencements | 开端
Setup | Preparación | Préparation | 准备
Drafting | Redacción | Rédaction | 起草
Training | Entrenamiento | Entraînement | 训练
Publishing | Publicación | Publication | 发布
Private beta | Beta privada | Bêta privée | 内测
A hand holding a fountain pen draws a glowing mark on the forehead of a small, round clay golem with a two-leaf sprout. Its eyes are just opening. | Una mano con una pluma estilográfica dibuja una marca luminosa en la frente de un pequeño gólem de arcilla, redondo, con un brote de dos hojas. Sus ojos apenas se abren. | Une main tenant un stylo-plume trace une marque lumineuse sur le front d’un petit golem d’argile tout rond, coiffé d’une pousse à deux feuilles. Ses yeux s’ouvrent à peine. | 一只握着钢笔的手，在一个圆圆的小泥土魔像额头上画下发光的印记，魔像头顶长着两片叶子的嫩芽，眼睛刚刚睁开。
Source | Fuente | Source | 来源
on its forehead | en su frente | sur son front | 在它额头上
It starts from writing you’ve already done, so the voice is yours, not a persona. | Parte de textos que ya escribiste, así que la voz es tuya, no un personaje. | Il part de ce que vous avez déjà écrit : la voix est la vôtre, pas un personnage. | 它从你已写过的文字出发，所以声音是你的，而不是某个人设。
Control | Control | Contrôle | 掌控
by the writing hand | junto a la mano que escribe | près de la main qui écrit | 在写字的手旁
Golem drafts. You edit, approve and post. | Golem redacta. Tú editas, apruebas y publicas. | Golem rédige. Vous modifiez, validez et publiez. | Golem 起草，你来修改、批准和发布。
Reading your writing | Leyendo tus textos | À la lecture de vos textes | 阅读你的文字
The golem sits cross-legged on the floor among bundles of letters, open notebooks and newsletters, reading one page with a cup of tea beside it. | El gólem está sentado con las piernas cruzadas en el suelo, entre fajos de cartas, cuadernos abiertos y newsletters, leyendo una página con una taza de té al lado. | Le golem est assis en tailleur par terre, parmi des liasses de lettres, des carnets ouverts et des newsletters, en train de lire une page, une tasse de thé à côté. | 魔像盘腿坐在地上，身边堆满成捆的信件、摊开的笔记本和通讯，一边读着一页纸，旁边放着一杯茶。
Paste in ten or more pieces you wrote yourself: posts, newsletters, emails. About 3,000 words is enough to start. | Pega diez o más textos escritos por ti: publicaciones, newsletters, correos. Unas 3.000 palabras bastan para empezar. | Collez dix textes ou plus écrits par vous : posts, newsletters, e-mails. Environ 3 000 mots suffisent pour commencer. | 粘贴十篇或更多你亲手写的文字：帖子、通讯、邮件。大约 3,000 词就够开始了。
Openers | Comienzos | Attaques | 开头
opens with a question | empieza con una pregunta | commence par une question | 以问题开头
on the page it’s reading | en la página que lee | sur la page qu’il lit | 在它正读的那页上
How you start is the strongest tell, so drafts open the way you usually do. | Cómo empiezas es lo que más te delata, así que los borradores empiezan como sueles hacerlo tú. | Votre façon de commencer est l’indice le plus fort : les brouillons commencent donc comme vous le faites d’habitude. | 开头方式最能暴露一个人，所以草稿会像你平时那样开头。
Sign-offs | Despedidas | Formules de fin | 结尾语
signs off “more soon” | se despide con “más pronto” | signe « à bientôt » | 以“回头再聊”结尾
on the sealed envelope | en el sobre cerrado | sur l’enveloppe cachetée | 在封好的信封上
Your usual closing line is kept, not swapped for a generic call to action. | Se mantiene tu frase de cierre habitual, sin cambiarla por una llamada a la acción genérica. | Votre formule de fin habituelle est conservée, pas remplacée par un appel à l’action générique. | 保留你惯用的结尾，而不是换成千篇一律的行动号召。
never uses semicolons | nunca usa punto y coma | n’utilise jamais de point-virgule | 从不用分号
in the newspapers | en los periódicos | dans les journaux | 在报纸里
Marks you avoid stay out of your drafts. | Los signos que evitas no aparecen en tus borradores. | Les signes que vous évitez restent hors de vos brouillons. | 你避免使用的标点不会出现在草稿里。
Studying your voice | Estudiando tu voz | À l’étude de votre voix | 研究你的声音
At a cluttered desk, the golem peers at a handwritten page through a brass magnifying glass. A corkboard of notes and red string hangs behind it. | En un escritorio desordenado, el gólem examina una página manuscrita con una lupa de latón. Detrás cuelga un tablero de corcho con notas e hilo rojo. | À un bureau encombré, le golem scrute une page manuscrite à travers une loupe en laiton. Derrière lui, un tableau de liège couvert de notes et de fil rouge. | 在凌乱的书桌前，魔像透过黄铜放大镜细看一页手稿。身后挂着钉满便条、牵着红线的软木板。
Golem measures how you write and turns that into a detailed style guide about you, not about “a brand”. | Golem mide cómo escribes y lo convierte en una guía de estilo detallada sobre ti, no sobre “una marca”. | Golem mesure votre façon d’écrire et en fait un guide de style détaillé à votre sujet, pas au sujet d’« une marque ». | Golem 测量你的写作方式，把它整理成一份关于你的详细风格指南，而不是关于“某个品牌”的。
Rhythm | Ritmo | Rythme | 节奏
14 words a sentence | 14 palabras por frase | 14 mots par phrase | 每句 14 词
under its own glass | bajo su propia lupa | sous sa propre loupe | 在它自己的放大镜下
Drafts match your average sentence length and how much it varies. | Los borradores igualan tu longitud media de frase y cuánto varía. | Les brouillons reprennent votre longueur moyenne de phrase et sa variation. | 草稿会匹配你的平均句长及其变化幅度。
loves a dash — like this | le encanta la raya — así | adore le tiret — comme ça | 爱用破折号——就像这样
on the corkboard | en el tablero de corcho | sur le tableau de liège | 在软木板上
Favourite marks show up at your rate, not more. | Los signos favoritos aparecen con tu frecuencia, no más. | Vos signes préférés apparaissent à votre rythme, pas plus. | 你偏爱的标点按你的频率出现，不会更多。
Structure | Estructura | Structure | 结构
point in the first line | la idea en la primera línea | l’idée dès la première ligne | 第一行就点题
by the compass | junto a la brújula | près de la boussole | 在指南针旁
If you lead with the point, drafts lead with it too. | Si empiezas por la idea principal, los borradores también. | Si vous commencez par l’essentiel, les brouillons aussi. | 如果你习惯开门见山，草稿也会如此。
Rough notes, two drafts | Notas en bruto, dos borradores | Notes brutes, deux brouillons | 粗略笔记，两份草稿
The golem types on a green typewriter that feeds out two pages side by side. A scribbled napkin sits under a stone by the machine. | El gólem escribe en una máquina de escribir verde que saca dos páginas una al lado de la otra. Junto a la máquina, una servilleta garabateada descansa bajo una piedra. | Le golem tape sur une machine à écrire verte qui sort deux pages côte à côte. Une serviette griffonnée est posée sous une pierre près de la machine. | 魔像在一台绿色打字机上打字，打字机并排吐出两页纸。机器旁，一张涂满字的餐巾纸压在石头下。
Give it rough notes. You get two drafts built from your samples, habits and style guide, with stock AI phrases banned. | Dale notas en bruto. Recibes dos borradores construidos con tus muestras, hábitos y guía de estilo, sin frases hechas de la IA. | Donnez-lui des notes brutes. Vous obtenez deux brouillons construits à partir de vos échantillons, habitudes et guide de style, sans formules toutes faites de l’IA. | 给它粗略笔记，你会得到两份依据你的样本、习惯和风格指南写成的草稿，AI 套话一律禁用。
Input | Entrada | Entrée | 输入
a napkin is enough | basta una servilleta | une serviette suffit | 一张餐巾纸就够
under the stone | bajo la piedra | sous la pierre | 在石头下
Rough notes work. Gaps are filled from your samples, not from stock phrases. | Las notas en bruto sirven. Los huecos se rellenan con tus muestras, no con frases hechas. | Les notes brutes suffisent. Les vides sont comblés à partir de vos échantillons, pas de formules toutes faites. | 粗略笔记就行。空白处用你的样本补全，而不是套话。
Choice | Elección | Choix | 选择
two drafts, you pick | dos borradores, tú eliges | deux brouillons, vous choisissez | 两份草稿，你来挑
on the typed pages | en las páginas mecanografiadas | sur les pages tapées | 在打好的纸页上
Two readings of the same notes. Which one you pick is a signal too. | Dos lecturas de las mismas notas. Cuál eliges también es una señal. | Deux lectures des mêmes notes. Celle que vous choisissez est aussi un signal. | 同一份笔记的两种解读。你选哪一份，本身也是一种信号。
Learning from edits | Aprendiendo de las ediciones | Apprendre des modifications | 从修改中学习
Under a desk lamp, the golem crosses out lines on a page with a red pencil, chin on its hand, crumpled paper on the desk. | Bajo un flexo, el gólem tacha líneas de una página con un lápiz rojo, con la barbilla apoyada en la mano y papeles arrugados sobre la mesa. | Sous une lampe de bureau, le golem raye des lignes au crayon rouge, le menton dans la main, du papier froissé sur le bureau. | 台灯下，魔像托着下巴，用红铅笔划掉纸上的句子，桌上散落着揉皱的纸团。
Every saved edit, from draft to what you actually wanted, goes into the next draft. | Cada edición guardada, del borrador a lo que de verdad querías, alimenta el siguiente borrador. | Chaque modification enregistrée, du brouillon à ce que vous vouliez vraiment, nourrit le brouillon suivant. | 每一次保存的修改，从草稿到你真正想要的版本，都会融入下一份草稿。
Vocabulary | Vocabulario | Vocabulaire | 词汇
you always cut “very” | siempre quitas “muy” | vous coupez toujours « très » | 你总会删掉“非常”
on the crossed-out page | en la página tachada | sur la page raturée | 在划掉的那页上
Words you keep deleting stop appearing in drafts. | Las palabras que borras una y otra vez dejan de aparecer en los borradores. | Les mots que vous supprimez sans cesse disparaissent des brouillons. | 你反复删除的词不会再出现在草稿里。
Learning | Aprendizaje | Apprentissage | 学习
every edit is a lesson | cada edición es una lección | chaque modification est une leçon | 每次修改都是一课
on the checklist | en la lista | sur la liste | 在清单上
Each draft and your final version are saved as a pair for training. | Cada borrador y tu versión final se guardan como un par para el entrenamiento. | Chaque brouillon et votre version finale sont enregistrés en paire pour l’entraînement. | 每份草稿和你的定稿会存成一对，用于训练。
Blocked | Bloqueado | Bloqué | 屏蔽
stock phrases, binned | frases hechas, a la papelera | formules toutes faites, à la poubelle | 套话，扔进纸篓
in the crumpled paper | en el papel arrugado | dans le papier froissé | 在揉皱的纸里
“Thrilled to announce”, “game-changer” and friends are blocked by default. | “Encantados de anunciar”, “revolucionario” y compañía están bloqueados por defecto. | « Ravis d’annoncer », « révolutionnaire » et compagnie sont bloqués par défaut. | “激动地宣布”“颠覆性”之类的说法默认屏蔽。
Can you tell? | ¿Notas la diferencia? | Saurez-vous faire la différence ? | 你分得出吗？
Two friends at a café table lean over two handwritten letters, comparing them, while the golem peeks out from behind a potted plant. | Dos amigos en la mesa de un café se inclinan sobre dos cartas manuscritas para compararlas, mientras el gólem se asoma tras una maceta. | Deux amis à une table de café se penchent sur deux lettres manuscrites pour les comparer, tandis que le golem pointe le nez derrière une plante en pot. | 两位朋友坐在咖啡馆桌边，俯身比较两封手写信，魔像从一盆植物后面探出头来。
Golem rewrites one of your real pieces from notes alone. Friends guess which is yours. Near 50% means they can’t tell. | Golem reescribe uno de tus textos reales solo a partir de notas. Tus amigos adivinan cuál es el tuyo. Cerca del 50 % significa que no notan la diferencia. | Golem réécrit l’un de vos vrais textes à partir de notes seules. Vos amis devinent lequel est le vôtre. Près de 50 %, ils ne font pas la différence. | Golem 仅凭笔记重写你的一篇真实文章，朋友们猜哪篇是你的。接近 50% 就说明他们分不出来。
Testing | Pruebas | Tests | 测试
friends are the judges | los amigos son los jueces | les amis sont les juges | 朋友就是评委
behind the plant | detrás de la planta | derrière la plante | 在植物后面
People who know you decide if it sounds like you, not a style score. | Deciden quienes te conocen si suena a ti, no una puntuación de estilo. | Ce sont vos proches qui décident si ça vous ressemble, pas un score de style. | 由认识你的人判断像不像你，而不是一个风格分数。
Metric | Métrica | Indicateur | 指标
50% = they can’t tell | 50 % = no notan la diferencia | 50 % = impossible de distinguer | 50% = 分不出
on the café table | en la mesa del café | sur la table du café | 在咖啡桌上
The fool rate: how often readers pick Golem’s post as yours. | La tasa de engaño: con qué frecuencia los lectores eligen la publicación de Golem como tuya. | Le taux de méprise : la fréquence à laquelle les lecteurs prennent le post de Golem pour le vôtre. | 骗过率：读者有多常把 Golem 写的帖子当成你的。
A model of your own | Un modelo propio | Un modèle à vous | 专属于你的模型
At a potter’s wheel, the golem shapes a tiny clay figure of a person. Shelves of earlier, rougher figures line the wall. | En un torno de alfarero, el gólem modela una pequeña figura de arcilla de una persona. En las estanterías de la pared, figuras anteriores y más toscas. | À un tour de potier, le golem façonne une minuscule figurine d’argile en forme de personne. Des étagères de figurines plus anciennes et plus grossières couvrent le mur. | 魔像在陶轮前捏一个小小的泥人。墙上的架子摆满了更早、更粗糙的泥人。
Each draft and your final version are kept together as one lesson. The pairs train a fine-tuned model that is yours alone, and your words never shape anyone else’s drafts. | Cada borrador y tu versión final se guardan juntos como una lección. Los pares entrenan un modelo ajustado que es solo tuyo, y tus palabras nunca moldean los borradores de nadie más. | Chaque brouillon et votre version finale sont conservés ensemble comme une leçon. Les paires entraînent un modèle affiné qui n’appartient qu’à vous, et vos mots ne façonnent jamais les brouillons de quelqu’un d’autre. | 每份草稿和你的定稿一起存为一课。这些修改对训练出一个只属于你的微调模型，你的文字绝不会影响别人的草稿。
a model shaped by you | un modelo moldeado por ti | un modèle façonné par vous | 由你塑造的模型
on the potter’s wheel | en el torno | sur le tour de potier | 在陶轮上
Your fine-tuned model learns from your edit pairs alone. | Tu modelo ajustado aprende solo de tus pares de ediciones. | Votre modèle affiné n’apprend que de vos paires de modifications. | 你的微调模型只从你的修改对中学习。
Progress | Progreso | Progrès | 进步
rough first, closer each time | tosco al principio, más cerca cada vez | brut au début, plus proche à chaque fois | 起初粗糙，越来越像
on the high shelf | en el estante alto | sur l’étagère du haut | 在高处的架子上
Early drafts are rougher. Each saved edit moves the next one closer. | Los primeros borradores son más toscos. Cada edición guardada acerca más el siguiente. | Les premiers brouillons sont plus bruts. Chaque modification enregistrée rapproche le suivant. | 早期草稿较粗糙。每次保存的修改都让下一份更接近你。
A person at a sunlit desk reads a page with a pen in hand, while the golem stands beside them holding out the next page. | Una persona en un escritorio soleado lee una página con un bolígrafo en la mano, mientras el gólem, a su lado, le tiende la página siguiente. | Une personne à un bureau ensoleillé lit une page, stylo à la main, tandis que le golem, à côté, lui tend la page suivante. | 一个人坐在洒满阳光的书桌前，手握钢笔读着一页纸，魔像站在一旁，递上下一页。
Approval | Aprobación | Validation | 批准
only you sign | solo tú firmas | vous seul signez | 只有你签字
at the pen tip | en la punta de la pluma | au bout du stylo | 在笔尖
Nothing goes out under your name that you haven’t read. | Nada sale con tu nombre sin que lo hayas leído. | Rien ne part sous votre nom sans que vous l’ayez lu. | 任何署你名字的内容，都必须先经过你阅读。
Editing | Edición | Modification | 编辑
change anything you like | cambia lo que quieras | changez ce que vous voulez | 想改什么都行
in the golem’s hands | en las manos del gólem | dans les mains du golem | 在魔像手里
Edit a draft as much as you want. Every change becomes a lesson for the next one. | Edita un borrador tanto como quieras. Cada cambio se convierte en una lección para el siguiente. | Modifiez un brouillon autant que vous voulez. Chaque changement devient une leçon pour le suivant. | 草稿随你怎么改。每一次改动都会成为下一份的功课。
your words stay sealed | tus palabras quedan selladas | vos mots restent scellés | 你的文字被封存
on the envelope | en el sobre | sur l’enveloppe | 在信封上
Samples and edits are never pooled into anyone else’s drafts. | Las muestras y ediciones nunca se mezclan en los borradores de nadie más. | Les échantillons et modifications ne sont jamais mis en commun dans les brouillons de quelqu’un d’autre. | 样本和修改绝不会混入别人的草稿。
Goodnight | Buenas noches | Bonne nuit | 晚安
At dusk, the golem walks down a cobbled lane with a satchel full of letters, turning back to wave under a pale moon. | Al anochecer, el gólem baja por un callejón empedrado con una cartera llena de cartas y se vuelve para saludar bajo una luna pálida. | Au crépuscule, le golem descend une ruelle pavée, une sacoche pleine de lettres, et se retourne pour saluer sous une lune pâle. | 黄昏时分，魔像背着装满信件的挎包走在石板小巷里，在淡淡的月光下回头挥手。
Golem is in private beta, onboarding founders and newsletter writers first. Leave your email below. | Golem está en beta privada y da acceso primero a fundadores y autores de newsletters. Deja tu correo abajo. | Golem est en bêta privée et accueille d’abord les fondateurs et les auteurs de newsletters. Laissez votre e-mail ci-dessous. | Golem 正在内测，优先接纳创始人和通讯作者。在下方留下你的邮箱。
Consistency | Coherencia | Constance | 一致性
same voice tomorrow | la misma voz mañana | la même voix demain | 明天还是同一个声音
on its face | en su cara | sur son visage | 在它脸上
Your profile persists, so every draft sounds like the same person. | Tu perfil se mantiene, así que cada borrador suena a la misma persona. | Votre profil persiste : chaque brouillon sonne comme la même personne. | 你的档案会一直保留，所以每份草稿听起来都像同一个人。
Formats | Formatos | Formats | 格式
posts, threads, letters | publicaciones, hilos, cartas | posts, fils, lettres | 帖子、推文串、信件
in the satchel | en la cartera | dans la sacoche | 在挎包里
Posts, threads, newsletters and emails, all in one voice. | Publicaciones, hilos, newsletters y correos, todo con una sola voz. | Posts, fils, newsletters et e-mails, d’une seule voix. | 帖子、推文串、通讯和邮件，全是同一个声音。
Beta | Beta | Bêta | 内测
founders & writers first | primero fundadores y autores | fondateurs et auteurs d’abord | 创始人和作者优先
by the moon | junto a la luna | près de la lune | 在月亮旁
The private beta onboards founders and newsletter writers first. | La beta privada da acceso primero a fundadores y autores de newsletters. | La bêta privée accueille d’abord les fondateurs et les auteurs de newsletters. | 内测优先接纳创始人和通讯作者。
Your writing stays yours | Tus textos siguen siendo tuyos | Vos textes restent les vôtres | 你的文字始终属于你
Last updated 9 December 2026 | Última actualización: 9 de diciembre de 2026 | Dernière mise à jour : 9 décembre 2026 | 最后更新：2026 年 12 月 9 日
Draft for the private beta. This page will be reviewed by a lawyer before Golem launches publicly. | Borrador para la beta privada. Un abogado revisará esta página antes del lanzamiento público de Golem. | Brouillon pour la bêta privée. Cette page sera relue par un avocat avant le lancement public de Golem. | 内测期间的草案。Golem 公开发布前，本页将由律师审核。
Golem learns one voice: yours. This page explains what we collect to do that, what we do with it, and what we never do. | Golem aprende una sola voz: la tuya. Esta página explica qué recopilamos para ello, qué hacemos con ello y qué no hacemos nunca. | Golem apprend une seule voix : la vôtre. Cette page explique ce que nous collectons pour cela, ce que nous en faisons et ce que nous ne faisons jamais. | Golem 只学一种声音：你的。本页说明我们为此收集什么、如何使用，以及我们绝不做的事。
What we collect | Qué recopilamos | Ce que nous collectons | 我们收集什么
Account details: | Datos de la cuenta: | Informations du compte : | 账户信息：
your name and email address. | tu nombre y tu correo electrónico. | votre nom et votre adresse e-mail. | 你的姓名和邮箱地址。
Writing samples: | Muestras de escritura: | Échantillons d’écriture : | 写作样本：
the posts, newsletters and emails you choose to upload. | las publicaciones, newsletters y correos que decidas subir. | les posts, newsletters et e-mails que vous choisissez d’importer. | 你选择上传的帖子、通讯和邮件。
Notes, drafts and edits: | Notas, borradores y ediciones: | Notes, brouillons et modifications : | 笔记、草稿和修改：
what you ask Golem to write, the drafts it produces, and the changes you make. | lo que pides a Golem que escriba, los borradores que produce y los cambios que haces. | ce que vous demandez à Golem d’écrire, les brouillons qu’il produit et les changements que vous faites. | 你让 Golem 写的内容、它生成的草稿，以及你做的修改。
Blind-test results: | Resultados de la prueba a ciegas: | Résultats du test à l’aveugle : | 盲测结果：
anonymous guesses from people you send the test to. | respuestas anónimas de las personas a las que envías la prueba. | les réponses anonymes des personnes à qui vous envoyez le test. | 你发送测试的对象所作的匿名猜测。
Basic usage data: | Datos básicos de uso: | Données d’utilisation de base : | 基本使用数据：
such as when you sign in and which features you use, so we can fix problems. | como cuándo inicias sesión y qué funciones usas, para poder corregir problemas. | comme le moment où vous vous connectez et les fonctions que vous utilisez, pour corriger les problèmes. | 例如你何时登录、使用了哪些功能，以便我们修复问题。
How we use it | Cómo lo usamos | Comment nous les utilisons | 我们如何使用
To build your voice profile and train a model on your edits. | Para crear tu perfil de voz y entrenar un modelo con tus ediciones. | Pour créer votre profil de voix et entraîner un modèle sur vos modifications. | 建立你的声音档案，并用你的修改训练模型。
To draft text for you, and to show you how close the drafts are to your voice. | Para redactar textos para ti y mostrarte cuánto se acercan los borradores a tu voz. | Pour rédiger des textes pour vous et vous montrer à quel point les brouillons sont proches de votre voix. | 为你起草文字，并告诉你草稿与你的声音有多接近。
To run and improve the service, and to contact you about your account. | Para operar y mejorar el servicio, y para contactarte sobre tu cuenta. | Pour faire fonctionner et améliorer le service, et vous contacter au sujet de votre compte. | 运行和改进服务，并就你的账户与你联系。
What we never do | Lo que nunca hacemos | Ce que nous ne faisons jamais | 我们绝不做的事
We never use your samples or edits to write for anyone else. | Nunca usamos tus muestras ni tus ediciones para escribir para otra persona. | Nous n’utilisons jamais vos échantillons ou modifications pour écrire pour quelqu’un d’autre. | 我们绝不用你的样本或修改为别人写作。
We never post anything on your behalf. | Nunca publicamos nada en tu nombre. | Nous ne publions jamais rien en votre nom. | 我们绝不以你的名义发布任何内容。
We never sell your data. | Nunca vendemos tus datos. | Nous ne vendons jamais vos données. | 我们绝不出售你的数据。
Who processes it | Quién los trata | Qui les traite | 谁处理这些数据
We use cloud hosting and AI model providers to store data and run models for us. They process it only on our instructions and under contract. | Usamos proveedores de alojamiento en la nube y de modelos de IA para guardar los datos y ejecutar modelos. Solo los tratan siguiendo nuestras instrucciones y bajo contrato. | Nous faisons appel à des hébergeurs cloud et à des fournisseurs de modèles d’IA pour stocker les données et faire tourner les modèles. Ils ne les traitent que sur nos instructions et sous contrat. | 我们使用云托管和 AI 模型服务商来存储数据和运行模型。他们只按我们的指示并依合同处理数据。
Your choices | Tus opciones | Vos choix | 你的选择
Download your samples, drafts and voice profile at any time. | Descarga tus muestras, borradores y perfil de voz cuando quieras. | Téléchargez vos échantillons, brouillons et profil de voix à tout moment. | 随时下载你的样本、草稿和声音档案。
Delete any sample, or your whole account. Deleting your account removes your writing and your trained model. | Elimina cualquier muestra o tu cuenta entera. Al eliminar tu cuenta se borran tus textos y tu modelo entrenado. | Supprimez n’importe quel échantillon, ou tout votre compte. Supprimer votre compte efface vos textes et votre modèle entraîné. | 删除任意样本或整个账户。删除账户会移除你的文字和训练好的模型。
Ask us what we hold about you. | Pregúntanos qué datos tenemos sobre ti. | Demandez-nous ce que nous détenons sur vous. | 询问我们持有你的哪些数据。
How long we keep it | Cuánto tiempo los guardamos | Combien de temps nous les gardons | 保存多久
For as long as your account is open. After you delete it, we remove your data within 30 days, except where the law requires us to keep something longer. | Mientras tu cuenta esté abierta. Cuando la eliminas, borramos tus datos en un plazo de 30 días, salvo cuando la ley nos obligue a conservar algo más tiempo. | Tant que votre compte est ouvert. Après sa suppression, nous effaçons vos données sous 30 jours, sauf si la loi nous oblige à conserver quelque chose plus longtemps. | 只要你的账户仍开着就保存。你删除账户后，我们会在 30 天内删除你的数据，法律要求保留更久的除外。
Contact | Contacto | Contact | 联系方式
Questions about privacy? Message | ¿Preguntas sobre privacidad? Escribe a | Des questions sur la confidentialité ? Écrivez à | 有隐私方面的问题？请给
Message | Escribe a | Écrivez à | 请给
Arjun Singh on LinkedIn | Arjun Singh en LinkedIn | Arjun Singh sur LinkedIn | LinkedIn 上的 Arjun Singh 发消息
. A dedicated privacy address will be listed here before launch. | . Antes del lanzamiento indicaremos aquí una dirección dedicada a la privacidad. | . Une adresse dédiée à la confidentialité sera indiquée ici avant le lancement. | 。正式发布前，我们会在此列出专门的隐私联系邮箱。
Terms of use | Términos de uso | Conditions d’utilisation | 使用条款
Draft for the private beta. These terms will be reviewed by a lawyer before Golem launches publicly. | Borrador para la beta privada. Un abogado revisará estos términos antes del lanzamiento público de Golem. | Brouillon pour la bêta privée. Ces conditions seront relues par un avocat avant le lancement public de Golem. | 内测期间的草案。Golem 公开发布前，本条款将由律师审核。
The beta | La beta | La bêta | 内测
Golem is in private beta. Features may change, break or be removed, and we may limit how many people can use it. The beta is free. | Golem está en beta privada. Las funciones pueden cambiar, fallar o desaparecer, y podemos limitar cuántas personas lo usan. La beta es gratuita. | Golem est en bêta privée. Les fonctionnalités peuvent changer, casser ou disparaître, et nous pouvons limiter le nombre d’utilisateurs. La bêta est gratuite. | Golem 正在内测。功能可能变化、出错或被移除，我们也可能限制使用人数。内测免费。
Your content | Tu contenido | Votre contenu | 你的内容
You own the writing you upload and the drafts Golem produces for you. You give us permission to store and process it only to provide Golem to you, as described in the | Eres dueño de los textos que subes y de los borradores que Golem produce para ti. Nos das permiso para guardarlos y tratarlos solo para ofrecerte Golem, como se describe en la | Vous êtes propriétaire des textes que vous importez et des brouillons que Golem produit pour vous. Vous nous autorisez à les stocker et les traiter uniquement pour vous fournir Golem, comme décrit dans la | 你上传的文字以及 Golem 为你生成的草稿归你所有。你授权我们仅为向你提供 Golem 而存储和处理它们，详见
privacy page | página de privacidad | page de confidentialité | 隐私页面
What you’re responsible for | De qué eres responsable | Ce dont vous êtes responsable | 你的责任
Only upload writing you have the right to use, normally your own. | Sube solo textos que tengas derecho a usar, normalmente los tuyos. | N’importez que des textes que vous avez le droit d’utiliser, en général les vôtres. | 只上传你有权使用的文字，通常是你自己写的。
Read every draft before you publish it. Golem never posts for you, and what you publish under your name is your decision. | Lee cada borrador antes de publicarlo. Golem nunca publica por ti, y lo que publicas con tu nombre es decisión tuya. | Lisez chaque brouillon avant de le publier. Golem ne publie jamais à votre place, et ce que vous publiez sous votre nom relève de votre décision. | 发布前请通读每份草稿。Golem 从不替你发布，以你名义发布什么由你决定。
Don’t use Golem to impersonate someone else, mislead people, or break the rules of the platforms you post on. | No uses Golem para hacerte pasar por otra persona, engañar a la gente o incumplir las normas de las plataformas donde publicas. | N’utilisez pas Golem pour vous faire passer pour quelqu’un d’autre, tromper les gens ou enfreindre les règles des plateformes où vous publiez. | 不得用 Golem 冒充他人、误导他人，或违反你所发布平台的规则。
Paid plans | Planes de pago | Offres payantes | 付费方案
When paid plans start, we’ll tell you the price in advance. Nothing is charged without your agreement, and you can cancel at any time. | Cuando empiecen los planes de pago, te diremos el precio por adelantado. No se cobra nada sin tu acuerdo y puedes cancelar cuando quieras. | Quand les offres payantes démarreront, nous vous indiquerons le prix à l’avance. Rien n’est facturé sans votre accord, et vous pouvez résilier à tout moment. | 付费方案推出时，我们会提前告知价格。未经你同意不会收费，你也可以随时取消。
No guarantees | Sin garantías | Aucune garantie | 不作保证
We work hard to make drafts sound like you, but AI makes mistakes. Golem is provided as is, and we aren’t liable for what is published using it. | Nos esforzamos para que los borradores suenen a ti, pero la IA comete errores. Golem se ofrece tal cual y no somos responsables de lo que se publique con él. | Nous travaillons dur pour que les brouillons vous ressemblent, mais l’IA fait des erreurs. Golem est fourni tel quel, et nous ne sommes pas responsables de ce qui est publié avec. | 我们努力让草稿听起来像你，但 AI 会出错。Golem 按现状提供，我们不对使用它发布的内容承担责任。
Ending your use | Dejar de usarlo | Fin d’utilisation | 停止使用
You can stop using Golem and delete your account at any time. We may suspend accounts that break these terms. | Puedes dejar de usar Golem y eliminar tu cuenta cuando quieras. Podemos suspender las cuentas que incumplan estos términos. | Vous pouvez arrêter d’utiliser Golem et supprimer votre compte à tout moment. Nous pouvons suspendre les comptes qui enfreignent ces conditions. | 你可以随时停止使用 Golem 并删除账户。违反本条款的账户可能被暂停。
Changes | Cambios | Modifications | 变更
If we change these terms, we’ll update this page and tell beta members about important changes. | Si cambiamos estos términos, actualizaremos esta página y avisaremos a los miembros de la beta de los cambios importantes. | Si nous modifions ces conditions, nous mettrons cette page à jour et informerons les membres de la bêta des changements importants. | 如果我们修改本条款，会更新本页，并就重要变更通知内测成员。
Talk to the founder | Habla con el fundador | Parlez au fondateur | 和创始人聊聊
A 20-minute call with Arjun Singh, who is building Golem. Useful if you’re a team, want to use Golem in your product, or just want to see it on your own writing. | Una llamada de 20 minutos con Arjun Singh, que está construyendo Golem. Útil si sois un equipo, quieres usar Golem en tu producto o simplemente quieres verlo con tus propios textos. | Un appel de 20 minutes avec Arjun Singh, qui construit Golem. Utile si vous êtes une équipe, si vous voulez intégrer Golem à votre produit, ou simplement le voir à l’œuvre sur vos propres textes. | 与正在打造 Golem 的 Arjun Singh 通话 20 分钟。适合团队、想在自己产品中使用 Golem 的人，或只是想看看它如何处理你自己文字的人。
What we’ll cover | De qué hablaremos | Ce que nous aborderons | 我们会聊什么
How you write today, and where it takes too long | Cómo escribes hoy y dónde se te va demasiado tiempo | Comment vous écrivez aujourd’hui, et où cela prend trop de temps | 你现在怎么写，哪里太耗时
A live look at Golem drafting from your notes | Una demostración en vivo de Golem redactando a partir de tus notas | Une démonstration en direct de Golem rédigeant à partir de vos notes | 现场演示 Golem 根据你的笔记起草
Team use and the API, if they’re relevant | Uso en equipo y la API, si te interesan | L’usage en équipe et l’API, si c’est pertinent | 团队使用和 API（如有需要）
How to book | Cómo reservar | Comment réserver | 如何预约
Send Arjun a message on LinkedIn with two or three times that suit you, and your time zone. You’ll get a calendar invite back. | Envía a Arjun un mensaje por LinkedIn con dos o tres horarios que te vengan bien y tu zona horaria. Recibirás una invitación de calendario. | Envoyez à Arjun un message sur LinkedIn avec deux ou trois créneaux qui vous conviennent, et votre fuseau horaire. Vous recevrez une invitation en retour. | 在 LinkedIn 上给 Arjun 发消息，附上两三个你方便的时间和你的时区。你会收到日历邀请。
Message Arjun on LinkedIn | Escribe a Arjun en LinkedIn | Écrire à Arjun sur LinkedIn | 在 LinkedIn 上联系 Arjun
`;

/* strings the page builds from parts: $n is kept as is, {n} is translated too */
const PAT = [
  [/^Plate (\d+) of (\d+)$/, 'Lámina $1 de $2', 'Planche $1 sur $2', '第 $1 幅，共 $2 幅'],
  [/^Plate (\d+): (.+)$/, 'Lámina $1: {2}', 'Planche $1 : {2}', '第 $1 幅：{2}'],
  [/^Plate (\d+), (.+)$/, 'Lámina $1, {2}', 'Planche $1, {2}', '第 $1 幅，{2}'],
  [/^Hidden note: (.+?), plate (\d+), (.+)$/, 'Nota oculta: {1}, lámina $2, {3}', 'Note cachée : {1}, planche $2, {3}', '隐藏笔记：{1}，第 $2 幅，{3}'],
  [/^(\d\d) · (.+)$/, '$1 · {2}', '$1 · {2}', '$1 · {2}'],
  [/^(\d\d) (.+)$/, '$1 {2}', '$1 {2}', '$1 {2}'],
  [/^Golem · New draft · (.+)$/, 'Golem · Nuevo borrador · {1}', 'Golem · Nouveau brouillon · {1}', 'Golem · 新草稿 · {1}'],
  [/^Approved\. Ready to paste into (.+)$/, 'Aprobado. Listo para pegar en {1}', 'Validé. Prêt à coller dans {1}', '已批准，可以粘贴到{1}'],
  [/^Which post did (.+) write\?$/, '¿Qué publicación escribió $1?', 'Quel post a écrit $1 ?', '$1 写的是哪一篇？'],
  [/^(.+) wrote this$/, 'Lo escribió $1', '$1 a écrit ceci', '这是 $1 写的'],
  [/^Letter ([AB])$/, 'Carta $1', 'Lettre $1', '信 $1'],
  [/^(You spotted it\.|Golem fooled you\.) You’ve picked Golem (\d+) of (\d+) times?\. At 50%, readers are guessing\.$/,
    '{1} Has elegido a Golem $2 de $3 veces. Al 50 %, los lectores adivinan al azar.',
    '{1} Vous avez choisi Golem $2 fois sur $3. À 50 %, les lecteurs devinent au hasard.',
    '{1}你选了 Golem $2 次，共猜 $3 次。到 50% 时，读者就是在瞎猜。'],
  [/^you: (\d+)%$/, 'tú: $1 %', 'vous : $1 %', '你：$1%'],
  [/^You picked Golem (\d+)% of the time; 50% means you can’t tell$/, 'Elegiste a Golem el $1 % de las veces; 50 % significa que no notas la diferencia', 'Vous avez choisi Golem $1 % du temps ; 50 % signifie que vous ne faites pas la différence', '你有 $1% 的时候选了 Golem；50% 意味着你分不出'],
  [/^Thanks, you’re on the list\. We’ll write to (.+) when there’s a place for you\.$/, 'Gracias, ya estás en la lista. Escribiremos a $1 cuando haya un hueco para ti.', 'Merci, vous êtes sur la liste. Nous écrirons à $1 dès qu’une place se libère.', '谢谢，你已在名单上。有名额时我们会写信到 $1。'],
  [/^· (\d+) of (\d+) found$/, '· $1 de $2 encontradas', '· $1 sur $2 trouvées', '· 已找到 $1 / $2'],
  [/^(.+) ·$/, '{1} ·', '{1} ·', '{1} ·'],
  [/^(.+) words:$/, '$1 palabras:', '$1 mots :', '$1 词：'],
  [/^\. (.+)$/, '. {1}', '. {1}', '。{1}'],
  [/^NO\. (\d+)$/, 'N.º $1', 'N° $1', '第 $1 号'],
  [/^(.+) · Golem$/, '{1} · Golem', '{1} · Golem', '{1} · Golem']
];

const D = { es: Object.create(null), fr: Object.create(null), zh: Object.create(null) };
DATA.split('\n').forEach(line => {
  if (!line.trim()) return;
  const p = line.split(' | ');
  if (p.length !== 4) { console.warn('i18n: bad line', line); return; }
  D.es[p[0]] = p[1]; D.fr[p[0]] = p[2]; D.zh[p[0]] = p[3];
});
D.zh['.'] = '。';

const norm = s => s.replace(/\s+/g, ' ').trim();
const CJK = /[⺀-鿿　-〿＀-￯]/;
let lang = 'en';

function tr(s, ctx) {
  const k = norm(s); if (!k || lang === 'en') return null;
  const d = D[lang];
  if (ctx && d[ctx + '>' + k] != null) return d[ctx + '>' + k];
  if (d[k] != null) return d[k];
  const col = { es: 1, fr: 2, zh: 3 }[lang];
  for (const p of PAT) {
    const m = k.match(p[0]); if (!m) continue;
    return p[col].replace(/\{(\d)\}|\$(\d)/g, (_, a, b) => b ? m[b] : (d[norm(m[a])] ?? m[a]));
  }
  return null;
}
const wrap = (src, t) => {
  let lead = src.match(/^\s*/)[0], trail = src.match(/\s*$/)[0];
  if (lang === 'zh') { if (CJK.test(t[0])) lead = ''; if (CJK.test(t[t.length - 1])) trail = ''; }
  return lead + t + trail;
};

/* every text node and label remembers its English so it can be put back */
const srcT = new WeakMap(), outT = new WeakMap(), srcA = new WeakMap();
const ATTRS = ['aria-label', 'placeholder', 'title', 'alt'];
const skip = el => !el || el.closest('script,style,[data-noi18n],[contenteditable="true"]');

function doText(n) {
  if (skip(n.parentElement)) return;
  let src = srcT.get(n);
  if (src === undefined || n.nodeValue !== outT.get(n)) { src = n.nodeValue; srcT.set(n, src); }
  let out = src;
  if (lang !== 'en' && src.trim()) { const t = tr(src, n.parentElement.tagName.toLowerCase()); if (t != null) out = wrap(src, t); }
  if (n.nodeValue !== out) n.nodeValue = out;
  outT.set(n, out);
}
function doAttr(el, a) {
  if (skip(el) || !el.hasAttribute(a)) return;
  let m = srcA.get(el); if (!m) srcA.set(el, m = {});
  const cur = el.getAttribute(a), rec = m[a];
  if (!rec || cur !== rec.out) m[a] = { src: cur, out: cur };
  const src = m[a].src; let out = src;
  if (lang !== 'en') { const t = tr(src); if (t != null) out = t; }
  if (cur !== out) el.setAttribute(a, out);
  m[a].out = out;
}
/* Chinese runs sentences together: drop the spaces left between translated pieces */
function tidy(root) {
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    if (n.nodeValue.trim() || skip(n.parentElement)) continue;
    let src = srcT.get(n);
    if (src === undefined || n.nodeValue !== outT.get(n)) { src = n.nodeValue; srcT.set(n, src); }
    const a = n.previousSibling && n.previousSibling.textContent, b = n.nextSibling && n.nextSibling.textContent;
    const out = lang === 'zh' && a && b && CJK.test(a[a.length - 1]) && CJK.test(b[0]) ? '' : src;
    if (n.nodeValue !== out) n.nodeValue = out;
    outT.set(n, out);
  }
}
function walk(root) {
  if (root.nodeType === 3) { doText(root); return; }
  if (root.nodeType !== 1) return;
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let n; while ((n = w.nextNode())) if (n.nodeValue.trim()) doText(n);
  [root, ...root.querySelectorAll('[aria-label],[placeholder],[title],[alt]')].forEach(el => ATTRS.forEach(a => el.hasAttribute && el.hasAttribute(a) && doAttr(el, a)));
  tidy(root);
}

let baseTitle = document.title;
const mo = new MutationObserver(ms => {
  mo.disconnect();
  for (const m of ms) {
    if (m.type === 'characterData') doText(m.target);
    else if (m.type === 'attributes') doAttr(m.target, m.attributeName);
    else { m.addedNodes.forEach(walk); if (lang === 'zh' && m.target.nodeType === 1) tidy(m.target); }
  }
  watch();
});
const watch = () => mo.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS });

/* the switch: a small menu in the header */
const css = `
.langsw{position:relative;display:inline-flex}
.langbtn{height:40px;min-width:40px;padding:0 12px 0 10px;border-radius:999px;border:1px solid #2b272133;background:#fffaf0aa;color:inherit;display:inline-flex;align-items:center;gap:6px;cursor:pointer;font:500 12.5px/1 "Geist Mono",ui-monospace,monospace;letter-spacing:.04em;transition:background .15s}
.langbtn:hover{background:#fffaf0}
.langbtn svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.5;flex:none}
.langmenu{position:absolute;right:0;top:calc(100% + 8px);z-index:60;margin:0;padding:6px;list-style:none;min-width:176px;border-radius:12px;background:#fbf4e4;border:1px solid #2b272126;box-shadow:0 18px 40px -16px #3a2a1466,0 2px 6px #3a2a1418}
.langmenu[hidden]{display:none}
.langmenu button{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;padding:9px 12px;border:0;border-radius:8px;background:none;color:#2b2721;font:400 15px/1.2 "Geist",system-ui,sans-serif;text-align:left;cursor:pointer}
.langmenu button:hover,.langmenu button:focus-visible{background:#2b272110;outline:none}
.langmenu button[aria-checked="true"]{color:#a4532d;font-weight:500}
.langmenu button[aria-checked="true"]::after{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
:is(.isdark,[data-theme="dark"]) .langbtn{background:#ffffff0a;border-color:#efe4cf40}
:is(.isdark,[data-theme="dark"]) .langmenu{background:#2f241a;border-color:#efe4cf2e}
:is(.isdark,[data-theme="dark"]) .langmenu button{color:#f6ead3}
:is(.isdark,[data-theme="dark"]) .langmenu button:hover,:is(.isdark,[data-theme="dark"]) .langmenu button:focus-visible{background:#ffffff12}
:is(.isdark,[data-theme="dark"]) .langmenu button[aria-checked="true"]{color:#f3c9a0}
@media (max-width:560px){.langbtn{padding:0;width:40px;justify-content:center}.langbtn .lcode{display:none}.top nav{gap:10px}}
.top nav .pill{white-space:nowrap}
@media (max-width:440px){.top nav>a:not(.pill){display:none}.top{padding:16px 18px}}
@media (max-width:380px){header nav .pill{padding:0 12px!important;font-size:13px}header .wmk{font-size:26px}}`;
const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

const sw = document.createElement('div');
sw.className = 'langsw'; sw.dataset.noi18n = '';
sw.innerHTML = `<button class="langbtn" type="button" aria-haspopup="true" aria-expanded="false" aria-controls="langmenu"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3z"/></svg><span class="lcode">EN</span></button>
<ul class="langmenu" id="langmenu" role="menu" hidden>${LANGS.map(l => `<li role="none"><button type="button" role="menuitemradio" aria-checked="false" data-l="${l[0]}" lang="${l[3]}">${l[2]}</button></li>`).join('')}</ul>`;
const btn = sw.querySelector('.langbtn'), menu = sw.querySelector('.langmenu');
const nav = document.querySelector('header nav, .top nav');
if (nav) nav.insertBefore(sw, nav.querySelector('#themebtn, .pill') || null);

const open = on => {
  menu.hidden = !on; btn.setAttribute('aria-expanded', String(on));
  if (on) (menu.querySelector('[aria-checked="true"]') || menu.querySelector('button')).focus();
};
btn.addEventListener('click', e => { e.stopPropagation(); open(menu.hidden); });
menu.addEventListener('click', e => { const b = e.target.closest('[data-l]'); if (!b) return; set(b.dataset.l, true); open(false); btn.focus(); });
menu.addEventListener('keydown', e => {
  const items = [...menu.querySelectorAll('button')], i = items.indexOf(document.activeElement);
  if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length].focus(); }
  else if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
  else if (e.key === 'Escape') { open(false); btn.focus(); }
  else if (e.key === 'Tab') open(false);
});
document.addEventListener('click', e => { if (!sw.contains(e.target)) open(false); });

function set(l, save) {
  if (!D[l] && l !== 'en') l = 'en';
  lang = l;
  const L = LANGS.find(x => x[0] === l);
  document.documentElement.lang = L[3];
  btn.querySelector('.lcode').textContent = L[1];
  btn.setAttribute('aria-label', `${WORD[l]}: ${L[2]}`);
  menu.querySelectorAll('[data-l]').forEach(b => b.setAttribute('aria-checked', String(b.dataset.l === l)));
  mo.disconnect();
  walk(document.body);
  document.title = l === 'en' ? baseTitle : (tr(baseTitle) || baseTitle);
  watch();
  if (save) try { localStorage.setItem('golem-lang', l); } catch (e) {}
}

let start = 'en';
try {
  const saved = localStorage.getItem('golem-lang');
  if (saved && (saved === 'en' || D[saved])) start = saved;
  else { const pref = (navigator.languages || [navigator.language]).map(x => String(x).slice(0, 2).toLowerCase()).find(x => x === 'en' || D[x]); if (pref) start = pref; }
} catch (e) {}
set(start, false);
window.golemLang = { set: l => set(l, true), get: () => lang, tr };
})();
