"""Blog articles, part 1. Text format: '## ' starts a heading, '- ' a list item, [text](/page/) a link.

These are starting texts. Once added to the database, edit them in Admin > Conteúdos e SEO.
"""

ARTICLES_1 = [
{
'slug':'blog/quanto-custa-reparar-ecra-telemovel','date':'2026-12-01','category':'Smartphone','image':'/images/blog/ecra.jpg',
'title':'Quanto custa reparar o ecrã de um telemóvel?','title_en':'How much does a phone screen repair cost?',
'seo_title':'Quanto custa reparar o ecrã de um telemóvel em Portugal?','seo_title_en':'How much does a phone screen repair cost in Portugal?',
'seo_description':'O preço de reparar um ecrã depende do modelo, do tipo de painel e da peça usada. Saiba o que pesa no orçamento e o que perguntar antes de aceitar.',
'seo_description_en':'Screen repair cost depends on the model, the type of panel and the part used. See what drives the quote and what to ask before accepting.',
'intro':'O preço depende sobretudo de três coisas: o modelo do telemóvel, o tipo de ecrã e a origem da peça. Por isso, um valor dado sem saber o modelo exato é apenas um palpite.',
'intro_en':'The price mostly depends on three things: the phone model, the type of screen and where the part comes from. Any figure given without the exact model is only a guess.',
'content':"""## O que faz variar o preço

Num telemóvel recente, o vidro, o sensor de toque e o painel de imagem costumam formar uma só peça. Quando parte apenas o vidro, é frequente ter de substituir o conjunto. É por isso que uma pequena racha pode custar quase o mesmo que um ecrã totalmente preto.

- **Modelo:** os topos de gama e os telemóveis dobráveis usam painéis mais caros.
- **Tipo de painel:** um ecrã OLED custa, em regra, mais do que um LCD.
- **Origem da peça:** original, compatível ou recondicionada.
- **Outros danos:** uma queda também pode afetar a moldura, a câmara ou a bateria.

## Peça original, compatível ou recondicionada

Uma peça original é fornecida pela marca. Uma compatível é feita por outro fabricante e a qualidade varia muito. Uma recondicionada aproveita um painel original com vidro novo. Nenhuma é sempre a escolha certa, mas tem o direito de saber qual vai ser montada no seu telemóvel.

Em alguns modelos, o sistema mostra um aviso quando deteta uma peça que não reconhece. Pergunte se isso acontece no seu caso e se alguma função, como o brilho automático, pode deixar de funcionar.

## O que deve perguntar antes de aceitar

- Que tipo de peça está incluída no orçamento?
- O valor inclui mão de obra e IVA?
- Que garantia tem a reparação e o que fica excluído?
- O que acontece se for encontrado outro dano?

## Enquanto espera pela reparação

Faça já uma [cópia de segurança](/blog/copia-de-seguranca-antes-de-reparar/), porque um ecrã que ainda responde pode deixar de responder. Cubra o vidro partido com película transparente para não se cortar e evite a humidade, que entra facilmente pelas rachas.

## Como obter um valor certo

Indique a marca, o modelo exato e o que o ecrã ainda faz: se tem imagem, se o toque responde e se existem manchas ou linhas. Com estes dados já é possível preparar um orçamento útil para a [reparação do seu smartphone](/reparacao-smartphone/) ou do [ecrã do seu iPhone](/reparacao-iphone/ecra/).""",
'content_en':"""## What makes the price change

On a recent phone, the glass, touch sensor and display panel usually form a single part. When only the glass breaks, the whole assembly often has to be replaced. That is why a small crack can cost almost as much as a completely black screen.

- **Model:** flagship and folding phones use more expensive panels.
- **Type of panel:** an OLED screen usually costs more than an LCD.
- **Origin of the part:** original, compatible or refurbished.
- **Other damage:** a drop can also affect the frame, camera or battery.

## Original, compatible or refurbished

An original part is supplied by the brand. A compatible one is made by another manufacturer and quality varies a lot. A refurbished one reuses an original panel with new glass. None is always the right choice, but you are entitled to know which one will be fitted to your phone.

On some models the system shows a notice when it detects a part it does not recognise. Ask whether this applies to you and whether any feature, such as automatic brightness, may stop working.

## What to ask before accepting

- Which type of part is included in the quote?
- Does the price include labour and VAT?
- What warranty covers the repair, and what is excluded?
- What happens if other damage is found?

## While you wait for the repair

Make a [backup](/blog/copia-de-seguranca-antes-de-reparar/) now, because a screen that still responds may stop responding. Cover broken glass with clear film so you do not cut yourself, and keep the phone away from moisture, which gets in easily through cracks.

## How to get an accurate price

Share the brand, the exact model and what the screen still does: whether there is an image, whether touch responds and whether there are stains or lines. With those details it is possible to prepare a useful quote for your [smartphone repair](/reparacao-smartphone/) or [iPhone screen](/reparacao-iphone/ecra/).""",
'faqs':[
{'q':'Posso continuar a usar o telemóvel com o ecrã partido?','a':'Pode, se o toque e a imagem funcionarem, mas com cuidado. As rachas deixam entrar humidade e tendem a aumentar. Faça uma cópia de segurança e proteja o vidro até à reparação.','q_en':'Can I keep using a phone with a cracked screen?','a_en':'You can if touch and image still work, but be careful. Cracks let moisture in and tend to spread. Make a backup and cover the glass until it is repaired.'},
{'q':'É possível trocar só o vidro?','a':'Em alguns modelos, sim, com equipamento próprio para separar o vidro do painel. Em muitos outros é mais seguro substituir o conjunto completo. A avaliação do modelo diz qual é o caso.','q_en':'Can only the glass be replaced?','a_en':'On some models, yes, using special equipment to separate the glass from the panel. On many others it is safer to replace the whole assembly. Assessing the model tells you which applies.'}]
},
{
'slug':'blog/reparar-ou-comprar-telemovel-novo','date':'2026-12-02','category':'Conselhos','image':'/images/blog/decidir.jpg',
'title':'Reparar ou comprar um telemóvel novo? Como decidir','title_en':'Repair your phone or buy a new one? How to decide',
'seo_title':'Reparar ou comprar telemóvel novo? 5 perguntas para decidir','seo_title_en':'Repair or buy a new phone? 5 questions to help you decide',
'seo_description':'Compare o custo da reparação com o valor do telemóvel, as atualizações que ainda vai receber e o uso que lhe dá. Um método simples em 5 perguntas.',
'seo_description_en':'Compare the repair cost with the phone value, the updates it will still receive and how you use it. A simple method in 5 questions.',
'intro':'Regra geral, reparar compensa quando o custo é claramente inferior ao valor do telemóvel, o equipamento ainda recebe atualizações de segurança e só existe uma avaria. Estas cinco perguntas ajudam a decidir.',
'intro_en':'As a rule, repair makes sense when it costs clearly less than the phone is worth, the device still gets security updates and there is only one fault. These five questions help you decide.',
'content':"""## 1. Quanto vale hoje o seu telemóvel?

Procure o preço do mesmo modelo, usado e em bom estado. É esse o valor a comparar com o orçamento, não o que pagou na altura. Se a reparação se aproximar ou ultrapassar esse valor, vale a pena pensar duas vezes.

## 2. Ainda recebe atualizações de segurança?

Um telemóvel sem atualizações continua a funcionar, mas fica mais exposto a falhas conhecidas. Consulte a página da marca para saber até quando o seu modelo tem suporte. Se ainda tiver anos pela frente, a reparação rende mais.

## 3. É uma avaria ou são várias?

Uma bateria gasta ou um ecrã partido são problemas isolados. Um telemóvel que aquece, reinicia e perde rede pode ter mais do que um problema. Peça uma avaliação completa antes de pagar a primeira reparação.

## 4. O que é que realmente o incomoda?

Muitas pessoas trocam de telemóvel por causa da autonomia ou da lentidão. Uma [bateria nova](/blog/quando-substituir-bateria-iphone/) resolve a primeira queixa em muitos casos. Libertar espaço e rever as aplicações ajuda na segunda.

## 5. Quanto custa mudar, além do preço?

Um telemóvel novo traz outros custos: capa, película, carregador e o tempo de [passar os dados](/transferencia-de-dados/) e voltar a ativar as aplicações do banco. Inclua-os na comparação.

## Casos em que reparar costuma fazer sentido

- O telemóvel tem poucos anos e só precisa de bateria, ecrã ou conector de carga.
- Está satisfeito com a câmara e com o desempenho.
- A reparação devolve-lhe pelo menos mais um ou dois anos de uso.

## Casos em que substituir pode ser melhor

- A placa principal está danificada e o modelo já não tem atualizações.
- Houve contacto com água salgada e as falhas continuam a aparecer.
- O orçamento fica próximo do preço de um equipamento recondicionado equivalente.

Se ainda tiver dúvidas, peça um orçamento primeiro. Saber o valor real da [reparação do smartphone](/reparacao-smartphone/) torna a decisão muito mais fácil.""",
'content_en':"""## 1. What is your phone worth today?

Look up the price of the same model, used and in good condition. That is the figure to compare with the quote, not what you originally paid. If the repair comes close to it or goes over, think twice.

## 2. Does it still get security updates?

A phone without updates keeps working but is more exposed to known flaws. Check the brand's website to see how long your model is supported. If it still has years ahead, the repair is better value.

## 3. Is it one fault or several?

A worn battery or a cracked screen is an isolated problem. A phone that overheats, restarts and loses signal may have more than one. Ask for a full assessment before paying for the first repair.

## 4. What actually bothers you?

Many people change phones because of battery life or slowness. A [new battery](/blog/quando-substituir-bateria-iphone/) solves the first complaint in many cases. Freeing up space and reviewing apps helps with the second.

## 5. What does switching cost besides the price?

A new phone brings other costs: case, screen protector, charger and the time spent [moving your data](/transferencia-de-dados/) and reactivating banking apps. Include them in the comparison.

## When repair usually makes sense

- The phone is a few years old and only needs a battery, screen or charging port.
- You are happy with the camera and performance.
- The repair gives you at least another year or two of use.

## When replacing may be better

- The main board is damaged and the model no longer gets updates.
- It was in salt water and faults keep appearing.
- The quote is close to the price of an equivalent refurbished device.

If you are still unsure, get a quote first. Knowing the real cost of the [smartphone repair](/reparacao-smartphone/) makes the decision much easier.""",
'faqs':[
{'q':'Compensa reparar um telemóvel com mais de cinco anos?','a':'Depende do modelo e das atualizações que ainda recebe. Uma bateria nova pode compensar; uma reparação de placa num modelo sem suporte raramente compensa.','q_en':'Is it worth repairing a phone that is more than five years old?','a_en':'It depends on the model and whether it still gets updates. A new battery can be worth it; a board repair on an unsupported model rarely is.'},
{'q':'Pedir um orçamento obriga-me a reparar?','a':'Não. O pedido serve para conhecer as opções. A reparação só avança depois de aceitar o valor e as condições.','q_en':'Does asking for a quote commit me to the repair?','a_en':'No. The request is there to show you the options. The repair only goes ahead once you accept the price and conditions.'}]
},
{
'slug':'blog/passar-dados-android-para-iphone','date':'2026-12-03','category':'Dados','image':'/images/blog/transferir.jpg',
'title':'Como passar os dados do Android para o iPhone','title_en':'How to move your data from Android to iPhone',
'seo_title':'Passar dados do Android para o iPhone: guia passo a passo','seo_title_en':'Move data from Android to iPhone: step-by-step guide',
'seo_description':'Passe contactos, fotografias, mensagens e WhatsApp do Android para o iPhone com a aplicação Move to iOS. Veja o que preparar e o que não passa.',
'seo_description_en':'Move contacts, photos, messages and WhatsApp from Android to iPhone with the Move to iOS app. See what to prepare and what does not transfer.',
'intro':'A forma mais direta é usar a aplicação Move to iOS, da Apple, durante a configuração inicial do iPhone. O ponto que mais falha é este: para passar o WhatsApp, o iPhone tem de ser novo ou ter sido reposto de fábrica.',
'intro_en':'The most direct way is Apple\'s Move to iOS app, used while you first set up the iPhone. The step people miss most: to bring WhatsApp across, the iPhone must be new or reset to factory settings.',
'content':"""## Antes de começar

- Carregue os dois telemóveis e mantenha-os ligados à corrente.
- Confirme que o iPhone tem espaço para tudo o que vai receber.
- Atualize o Android, o WhatsApp e a aplicação Move to iOS.
- Tenha consigo o código do Android e os dados da sua conta Apple.

## Passo a passo

Ligue o iPhone e siga a configuração até ao ecrã de transferência de dados. Escolha a opção para passar a partir do Android e abra a aplicação Move to iOS no telemóvel antigo. Introduza no Android o código que aparece no iPhone e escolha o que quer levar.

Deixe os dois equipamentos lado a lado até a barra terminar no iPhone. Não mude de aplicação no Android durante o processo, mesmo que pareça ter acabado. Se a ligação falhar, desligue os dados móveis do Android e tente outra vez.

## O que passa e o que não passa

Passam, em regra, contactos, histórico de mensagens, fotografias, vídeos, marcadores e calendários. Algumas aplicações gratuitas também são sugeridas, se existirem na App Store.

Ficam de fora as aplicações pagas, que são compradas de novo, e os dados internos de muitos jogos. As aplicações bancárias e de autenticação têm de ser ativadas outra vez por si.

## O caso do WhatsApp

As conversas do WhatsApp passam durante esta mesma configuração e com o mesmo número de telefone. Se já está a usar o iPhone há algum tempo, a opção não aparece sem repor o equipamento. Segundo a ajuda do WhatsApp, esta transferência não está disponível para o WhatsApp Business.

## Não apague já o Android

Antes de repor o telemóvel antigo, abra no iPhone algumas conversas, fotografias antigas e contactos ao acaso. Só depois faz sentido apagar, [vender ou reciclar](/blog/telemovel-antigo-vender-doar-reciclar/) o equipamento.

## Quando pedir ajuda

Se o Android tem o ecrã partido, não liga ou fica sem memória a meio, o processo normal não funciona. Nesses casos veja o nosso serviço de [transferência de dados](/transferencia-de-dados/) ou, se o telemóvel não arranca, o de [recuperação de dados](/recuperacao-de-dados/).""",
'content_en':"""## Before you start

- Charge both phones and keep them plugged in.
- Check that the iPhone has room for everything it will receive.
- Update Android, WhatsApp and the Move to iOS app.
- Have the Android passcode and your Apple account details ready.

## Step by step

Turn on the iPhone and follow the setup until the data transfer screen. Choose the option to move from Android and open Move to iOS on the old phone. Enter on the Android the code shown on the iPhone and choose what to bring.

Leave the two devices side by side until the bar finishes on the iPhone. Do not switch apps on the Android during the process, even if it seems to have finished. If the connection fails, turn off mobile data on the Android and try again.

## What transfers and what does not

Contacts, message history, photos, videos, bookmarks and calendars usually transfer. Some free apps are also suggested if they exist on the App Store.

Paid apps are left out and have to be bought again, as is the internal data of many games. Banking and authentication apps must be activated again by you.

## WhatsApp

WhatsApp chats move during this same setup and with the same phone number. If you have been using the iPhone for a while, the option will not appear unless you reset it. According to WhatsApp's help pages, this transfer is not available for WhatsApp Business.

## Do not erase the Android yet

Before resetting the old phone, open a few chats, older photos and random contacts on the iPhone. Only then does it make sense to erase, [sell or recycle](/blog/telemovel-antigo-vender-doar-reciclar/) it.

## When to ask for help

If the Android has a broken screen, will not turn on or runs out of memory halfway, the normal process will not work. In those cases see our [data transfer](/transferencia-de-dados/) service or, if the phone does not start, [data recovery](/recuperacao-de-dados/).""",
'faqs':[
{'q':'Quanto tempo demora a transferência?','a':'Depende da quantidade de fotografias e vídeos e da ligação. Pode ir de alguns minutos a várias horas. Reserve tempo e mantenha os dois telemóveis a carregar.','q_en':'How long does the transfer take?','a_en':'It depends on how many photos and videos you have and on the connection. It can take from a few minutes to several hours. Set time aside and keep both phones charging.'},
{'q':'Já configurei o iPhone. Ainda posso passar o WhatsApp?','a':'Só repondo o iPhone para as definições de fábrica e começando de novo. Faça antes uma cópia do que já guardou no iPhone.','q_en':'I have already set up the iPhone. Can I still move WhatsApp?','a_en':'Only by resetting the iPhone to factory settings and starting again. Back up anything already saved on the iPhone first.'}]
},
{
'slug':'blog/telemovel-com-virus-sinais','date':'2026-12-04','category':'Segurança','image':'/images/blog/virus.jpg',
'title':'O meu telemóvel tem vírus? Sinais e o que fazer','title_en':'Does my phone have a virus? Signs and what to do',
'seo_title':'Telemóvel com vírus? Sinais, o que fazer e como remover','seo_title_en':'Phone virus? Signs, what to do and how to remove it',
'seo_description':'Publicidade fora das aplicações, bateria que desaparece e mensagens que não enviou são sinais de alerta. Veja como confirmar e limpar o telemóvel.',
'seo_description_en':'Adverts outside apps, battery draining and messages you did not send are warning signs. Learn how to confirm it and clean your phone.',
'intro':'Publicidade que aparece fora das aplicações, programas que não instalou e mensagens enviadas em seu nome são os sinais mais fortes. Se os vê, desligue a internet do telemóvel e siga os passos abaixo antes de voltar a entrar no banco.',
'intro_en':'Adverts appearing outside apps, programs you did not install and messages sent in your name are the strongest signs. If you see them, take the phone offline and follow the steps below before using your bank again.',
'content':"""## Sinais fortes e sinais fracos

Uma bateria que dura pouco ou um telemóvel quente podem ter muitas causas, desde uma bateria gasta a uma atualização recente. São sinais fracos. Estes são mais sérios:

- Anúncios em ecrã inteiro quando não está a usar nenhuma aplicação.
- Aplicações que não reconhece ou que não consegue desinstalar.
- Mensagens ou chamadas que não fez.
- Pedidos para ativar permissões de acessibilidade ou de administrador.
- Consumo de dados muito acima do habitual.

## O que fazer primeiro

Ative o modo de avião. Assim corta a comunicação de uma aplicação maliciosa com o exterior. A partir de outro equipamento, altere a palavra-passe do email e do banco e avise o banco se notar movimentos estranhos.

## Como limpar um Android

- Reinicie em modo de segurança, se o seu modelo permitir. As aplicações instaladas por si ficam suspensas.
- Veja a lista de aplicações e desinstale as que não reconhece ou que instalou pouco antes do problema.
- Se uma não deixa desinstalar, retire-lhe primeiro a permissão de administrador do dispositivo.
- Faça uma análise com o Google Play Protect e instale as atualizações pendentes.

## E no iPhone?

É menos comum, porque as aplicações vêm da App Store. Os casos mais frequentes são calendários com convites falsos, perfis de configuração desconhecidos e páginas que insistem que o telemóvel está infetado. Apague a subscrição do calendário, remova os perfis que não reconhece nas definições e limpe os dados do Safari.

## Avisos que são burlas

Uma página na internet não consegue analisar o seu telemóvel. Se um aviso diz que tem vírus e pede para ligar, pagar ou instalar algo, feche a página. É uma das formas mais comuns de ser realmente infetado.

## Quando repor de fábrica

Se os sinais voltarem depois da limpeza, guarde fotografias e contactos e reponha o telemóvel. Não restaure as aplicações todas de uma vez, para não trazer o problema de volta. Se preferir não arriscar, peça [ajuda para remover o vírus](/remocao-de-virus/).""",
'content_en':"""## Strong signs and weak signs

Short battery life or a warm phone can have many causes, from a worn battery to a recent update. Those are weak signs. These are more serious:

- Full-screen adverts when you are not using any app.
- Apps you do not recognise or cannot uninstall.
- Messages or calls you did not make.
- Requests to enable accessibility or administrator permissions.
- Data usage far above normal.

## What to do first

Turn on aeroplane mode. This stops a malicious app from communicating. From another device, change your email and banking passwords, and tell your bank if you notice anything strange.

## How to clean an Android phone

- Restart in safe mode if your model allows it. Apps you installed are suspended.
- Check the app list and uninstall any you do not recognise or that you installed just before the problem.
- If one will not uninstall, remove its device administrator permission first.
- Run a Google Play Protect scan and install pending updates.

## What about iPhone?

It is less common because apps come from the App Store. The usual cases are calendars full of fake invitations, unknown configuration profiles and web pages insisting the phone is infected. Delete the calendar subscription, remove profiles you do not recognise in settings and clear Safari data.

## Warnings that are scams

A web page cannot scan your phone. If a warning says you have a virus and asks you to call, pay or install something, close the page. It is one of the most common ways to actually get infected.

## When to reset the phone

If the signs return after cleaning, save your photos and contacts and reset the phone. Do not restore every app at once, or you may bring the problem back. If you would rather not risk it, ask for [help removing the virus](/remocao-de-virus/).""",
'faqs':[
{'q':'Um antivírus resolve sempre o problema?','a':'Nem sempre. Ajuda a encontrar ameaças conhecidas, mas algumas aplicações abusivas usam permissões que aceitou e têm de ser retiradas à mão.','q_en':'Does an antivirus always fix the problem?','a_en':'Not always. It helps find known threats, but some abusive apps rely on permissions you accepted and have to be removed manually.'},
{'q':'Repor de fábrica elimina o vírus?','a':'Na grande maioria dos casos, sim. Também apaga tudo o que está no telemóvel, por isso guarde primeiro os seus dados.','q_en':'Does a factory reset remove the virus?','a_en':'In the vast majority of cases, yes. It also erases everything on the phone, so save your data first.'}]
},
{
'slug':'blog/recuperar-fotografias-apagadas','date':'2026-12-05','category':'Dados','image':'/images/blog/fotos.jpg',
'title':'Como recuperar fotografias apagadas do telemóvel','title_en':'How to recover deleted photos from your phone',
'seo_title':'Recuperar fotos apagadas do telemóvel: o que fazer já','seo_title_en':'Recover deleted photos from your phone: what to do now',
'seo_description':'Apagou fotografias sem querer? Veja primeiro a pasta de eliminados e as cópias na nuvem. Saiba os prazos e porque deve parar de usar o telemóvel.',
'seo_description_en':'Deleted photos by mistake? Check the deleted items folder and cloud copies first. Learn the time limits and why you should stop using the phone.',
'intro':'Comece pela pasta de eliminados: no iPhone e no Google Fotos, as fotografias apagadas ficam lá cerca de 30 dias. Se não estiverem, pare de usar o telemóvel, porque cada ficheiro novo reduz as hipóteses de recuperação.',
'intro_en':'Start with the deleted items folder: on iPhone and in Google Photos, deleted pictures stay there for about 30 days. If they are not there, stop using the phone, because every new file lowers the chance of recovery.',
'content':"""## 1. Veja a pasta de eliminados

No iPhone, abra a aplicação Fotografias e procure o álbum de apagadas recentemente. No Google Fotos, abra o Lixo. Desde setembro de 2026, o Google Fotos guarda os itens apagados durante 30 dias, e não os 60 que indicava antes para ficheiros com cópia de segurança.

Nos telemóveis Samsung, a aplicação Galeria pode ter um lixo próprio. Veja também o de aplicações como o gestor de ficheiros.

## 2. Procure outras cópias

- iCloud, Google Fotos, OneDrive ou Dropbox, a partir de um computador.
- Conversas do WhatsApp, Messenger ou email onde partilhou as imagens.
- O computador onde costuma ligar o telemóvel.
- O cartão de memória, se o telemóvel tiver um.
- Familiares ou amigos que receberam as fotografias.

## 3. Se não encontrou, pare

Quando apaga um ficheiro em definitivo, o espaço fica disponível para outros. Cada fotografia nova, atualização ou aplicação pode ocupar esse espaço. Ative o modo de avião e evite usar a câmara.

## Porque é mais difícil do que num computador

Os telemóveis atuais encriptam a memória. Quando um ficheiro é apagado em definitivo, a chave que permitia lê-lo também pode desaparecer. Por isso, desconfie de quem promete recuperar tudo. Com cartões de memória e discos, as hipóteses costumam ser melhores.

## Cuidado com programas milagrosos

Muitos programas mostram miniaturas e pedem pagamento para as guardar, sem garantia de que o ficheiro original exista. Outros pedem acesso total ao telemóvel. Instalar seja o que for no equipamento também pode escrever por cima do que quer recuperar.

## Quando o telemóvel não liga

É uma situação diferente: as fotografias podem estar intactas e o problema ser outro, como o ecrã, a bateria ou o conector. Pôr o telemóvel a funcionar, mesmo que por pouco tempo, pode bastar para copiar tudo. Conte-nos o que aconteceu no pedido de [recuperação de dados](/recuperacao-de-dados/).

## Para não voltar a acontecer

Ative a cópia automática das fotografias e confirme uma vez por mês que está a funcionar. Veja como no nosso guia sobre [cópias de segurança](/blog/copia-de-seguranca-antes-de-reparar/).""",
'content_en':"""## 1. Check the deleted items folder

On iPhone, open Photos and look for the recently deleted album. In Google Photos, open the Bin. Since September 2026, Google Photos keeps deleted items for 30 days rather than the 60 it previously gave for backed-up files.

On Samsung phones, the Gallery app may have its own bin. Check other apps too, such as the file manager.

## 2. Look for other copies

- iCloud, Google Photos, OneDrive or Dropbox, from a computer.
- WhatsApp, Messenger or email conversations where you shared the pictures.
- The computer you usually connect the phone to.
- The memory card, if the phone has one.
- Family or friends who received the photos.

## 3. If you did not find them, stop

When a file is permanently deleted, its space becomes available to others. Every new photo, update or app can take that space. Turn on aeroplane mode and avoid using the camera.

## Why it is harder than on a computer

Modern phones encrypt their storage. When a file is permanently deleted, the key needed to read it may disappear too. Be wary of anyone who promises to recover everything. With memory cards and drives the chances are usually better.

## Beware of miracle software

Many programs show thumbnails and ask for payment to save them, with no guarantee that the original file exists. Others ask for full access to the phone. Installing anything on the device can also overwrite what you want to recover.

## When the phone does not turn on

This is a different situation: the photos may be intact and the problem may be the screen, battery or charging port. Getting the phone to work, even briefly, can be enough to copy everything. Tell us what happened in your [data recovery](/recuperacao-de-dados/) request.

## So it does not happen again

Turn on automatic photo backup and check once a month that it is working. See how in our guide to [backups](/blog/copia-de-seguranca-antes-de-reparar/).""",
'faqs':[
{'q':'Passaram mais de 30 dias. Ainda é possível?','a':'Na pasta de eliminados, não. Pode existir uma cópia na nuvem, no computador ou em conversas. Num cartão de memória, uma avaliação técnica ainda pode ter resultados.','q_en':'More than 30 days have passed. Is it still possible?','a_en':'Not from the deleted items folder. There may be a copy in the cloud, on a computer or in chats. On a memory card, a technical assessment may still get results.'},
{'q':'As fotografias apagadas do WhatsApp recuperam-se?','a':'Se estavam guardadas na galeria ou numa cópia de segurança do WhatsApp, talvez. Veja primeiro a galeria e peça a quem as enviou para reenviar.','q_en':'Can deleted WhatsApp photos be recovered?','a_en':'If they were saved in the gallery or in a WhatsApp backup, perhaps. Check the gallery first and ask the sender to share them again.'}]
},
{
'slug':'blog/telemovel-nao-carrega','date':'2026-12-06','category':'Smartphone','image':'/images/blog/carregar.jpg',
'title':'O telemóvel não carrega: 7 verificações antes de reparar','title_en':'Phone not charging: 7 checks before you repair it',
'seo_title':'Telemóvel não carrega? 7 verificações antes de reparar','seo_title_en':'Phone not charging? 7 checks before you repair it',
'seo_description':'Cabo, carregador, porta com sujidade ou bateria gasta: descubra por que motivo o telemóvel não carrega com 7 verificações simples e seguras.',
'seo_description_en':'Cable, charger, dirty port or worn battery: find out why your phone will not charge with 7 simple, safe checks.',
'intro':'Na maioria dos casos, a causa é simples: um cabo estragado, um carregador fraco ou cotão na porta de carga. Faça estas verificações por ordem antes de pensar numa reparação.',
'intro_en':'In most cases the cause is simple: a damaged cable, a weak charger or lint in the charging port. Go through these checks in order before thinking about a repair.',
'content':"""## Primeiro, a segurança

Se o telemóvel esteve em contacto com líquidos, não o ligue ao carregador. Se a bateria está [inchada](/blog/bateria-inchada-o-que-fazer/) ou o equipamento aquece muito, pare aqui e peça ajuda.

## 1. Experimente outro cabo

É a peça que mais falha. Um cabo pode parecer perfeito por fora e estar partido por dentro, junto à ficha. Use um que funcione noutro telemóvel.

## 2. Troque o carregador e a tomada

Teste com outro carregador e ligue-o diretamente à parede. As portas USB de um computador ou de uma televisão podem ser demasiado fracas para carregar um telemóvel recente.

## 3. Olhe para dentro da porta de carga

Use uma luz. O cotão dos bolsos acumula-se no fundo e impede a ficha de encaixar. Se a ficha não entra até ao fim, é provavelmente isso. Com o telemóvel desligado, retire a sujidade com um palito de madeira ou plástico, sem forçar. Não use agulhas nem clipes, que podem provocar um curto-circuito.

## 4. Reinicie o telemóvel

Um erro do sistema pode impedir o ecrã de carga de aparecer. Reinicie, instale as atualizações pendentes e volte a testar.

## 5. Dê-lhe tempo

Depois de uma descarga completa, alguns telemóveis demoram vários minutos a dar sinal de vida. Deixe-o ligado meia hora antes de concluir que não carrega.

## 6. Teste o carregamento sem fios

Se o seu modelo o permite, esta é uma boa pista. Se carrega sem fios e não carrega por cabo, o problema está quase certamente na porta.

## 7. Veja o estado da bateria

Se carrega até certo ponto e desce depressa, ou se o telemóvel se desliga com percentagem, a bateria pode estar no fim da vida.

## O que dizer a quem vai reparar

Indique quais destas verificações fez e o resultado. Diga se a ficha abana, se só carrega numa posição e se houve uma queda. Com esta informação, é mais fácil perceber se precisa de um [conector de carga](/reparacao-iphone/conector-carga/), de uma bateria ou de outra [reparação do smartphone](/reparacao-smartphone/).""",
'content_en':"""## Safety first

If the phone has been in contact with liquid, do not connect the charger. If the battery is [swollen](/blog/bateria-inchada-o-que-fazer/) or the device gets very hot, stop here and ask for help.

## 1. Try another cable

It is the part that fails most often. A cable can look perfect on the outside and be broken inside, near the plug. Use one that works with another phone.

## 2. Change the charger and the socket

Test with another charger plugged directly into the wall. USB ports on a computer or TV may be too weak to charge a recent phone.

## 3. Look inside the charging port

Use a light. Pocket lint builds up at the bottom and stops the plug from seating. If the plug does not go all the way in, that is probably it. With the phone switched off, remove the dirt gently with a wooden or plastic toothpick. Do not use needles or paper clips, which can cause a short circuit.

## 4. Restart the phone

A system error can stop the charging screen from appearing. Restart, install pending updates and test again.

## 5. Give it time

After a complete discharge, some phones take several minutes to show signs of life. Leave it connected for half an hour before deciding it is not charging.

## 6. Test wireless charging

If your model supports it, this is a good clue. If it charges wirelessly but not by cable, the problem is almost certainly the port.

## 7. Check the battery condition

If it charges to a certain point and drops quickly, or the phone switches off with charge remaining, the battery may be at the end of its life.

## What to tell the repairer

Say which of these checks you did and the result. Mention whether the plug wobbles, whether it only charges in one position and whether it was dropped. This makes it easier to tell whether you need a [charging port](/reparacao-iphone/conector-carga/), a battery or another [smartphone repair](/reparacao-smartphone/).""",
'faqs':[
{'q':'Posso limpar a porta com ar comprimido?','a':'Com cuidado e em jatos curtos, com a lata na vertical. Se a deitar, pode sair líquido frio. Um palito de madeira costuma ser suficiente para o cotão.','q_en':'Can I clean the port with compressed air?','a_en':'Carefully, in short bursts and with the can upright. If you tilt it, cold liquid can come out. A wooden toothpick is usually enough for lint.'},
{'q':'Um carregador mais potente estraga a bateria?','a':'Um carregador de qualidade e compatível não, porque é o telemóvel que define a potência que recebe. Evite carregadores sem marca nem certificação.','q_en':'Will a more powerful charger damage the battery?','a_en':'A good, compatible charger will not, because the phone decides how much power it draws. Avoid unbranded, uncertified chargers.'}]
},
{
'slug':'blog/computador-lento-o-que-fazer','date':'2026-12-07','category':'Computador','image':'/images/blog/lento.jpg',
'title':'Computador lento: as causas mais comuns e o que fazer','title_en':'Slow computer: the most common causes and what to do',
'seo_title':'Computador lento? Causas comuns e o que fazer passo a passo','seo_title_en':'Slow computer? Common causes and what to do, step by step',
'seo_description':'Disco cheio, programas no arranque, pouca memória ou vírus. Aprenda a descobrir o que está a atrasar o seu computador e o que vale a pena melhorar.',
'seo_description_en':'Full drive, startup programs, too little memory or a virus. Learn how to find what is slowing your computer down and what is worth upgrading.',
'intro':'Um computador lento tem, quase sempre, uma de quatro causas: disco cheio ou antigo, demasiados programas no arranque, pouca memória ou software malicioso. Descobrir qual é demora menos de dez minutos.',
'intro_en':'A slow computer almost always has one of four causes: a full or old drive, too many startup programs, too little memory or malicious software. Finding out which one takes less than ten minutes.',
'content':"""## Descubra o que está no limite

No Windows, abra o Gestor de Tarefas com Ctrl + Shift + Esc e veja o separador Desempenho. No Mac, abra o Monitor de Atividade. Use o computador como de costume e repare no que sobe para perto do máximo: processador, memória ou disco.

## Disco perto dos 100%

Se o disco está sempre ocupado e o computador ainda usa um disco rígido tradicional, é essa a causa mais provável. Trocar para um SSD é, em regra, a melhoria que mais se nota num computador com alguns anos.

Confirme também o espaço livre. Um disco quase cheio deixa o sistema sem margem para trabalhar. Apague transferências antigas, esvazie a reciclagem e desinstale o que não usa.

## Memória no limite

Se a memória fica perto do máximo com o navegador e mais um ou dois programas, feche separadores e extensões. Se acontecer todos os dias, pode compensar aumentar a memória, quando o modelo permite. Em muitos portáteis recentes, vem soldada e não se pode trocar.

## Arranque demorado

- No Windows, desative no Gestor de Tarefas os programas de arranque de que não precisa.
- No Mac, reveja os itens de início de sessão nas definições.
- Mantenha ativo o antivírus e o que for do fabricante do equipamento.

## Processador ocupado sem motivo

Um programa desconhecido a usar muito processador merece atenção. Pode ser uma atualização, mas também pode ser software malicioso. Se aparecerem janelas de publicidade ou a página inicial tiver mudado, veja o nosso serviço de [remoção de vírus](/remocao-de-virus/).

## E se aquece?

Um computador quente reduz a velocidade para se proteger. Se a ventoinha está sempre no máximo, leia o guia sobre [portáteis que aquecem](/blog/portatil-a-aquecer/).

## O que evitar

Desconfie dos programas que prometem acelerar o computador com um clique. Muitos não fazem nada de útil e alguns instalam publicidade. E, antes de formatar, faça uma cópia de segurança e confirme que ela abre noutro equipamento.

## Vale a pena melhorar?

Se o processador ainda responde bem, um SSD ou mais memória podem dar vários anos ao equipamento. Indique o modelo e o que sente no dia a dia quando pedir a avaliação do seu [computador](/reparacao-computador/) ou [portátil](/reparacao-portatil/).""",
'content_en':"""## Find out what is at its limit

On Windows, open Task Manager with Ctrl + Shift + Esc and look at the Performance tab. On a Mac, open Activity Monitor. Use the computer as usual and notice what climbs close to the maximum: processor, memory or disk.

## Disk close to 100%

If the disk is always busy and the computer still uses a traditional hard drive, that is the most likely cause. Switching to an SSD is usually the most noticeable upgrade on a computer that is a few years old.

Check free space too. An almost full drive leaves the system no room to work. Delete old downloads, empty the bin and uninstall what you do not use.

## Memory at its limit

If memory gets close to the maximum with the browser and one or two other programs, close tabs and extensions. If it happens every day, adding memory may be worthwhile where the model allows it. On many recent laptops it is soldered and cannot be changed.

## Slow startup

- On Windows, use Task Manager to disable startup programs you do not need.
- On a Mac, review login items in settings.
- Keep your antivirus and the manufacturer's own tools enabled.

## Processor busy for no reason

An unknown program using a lot of processor deserves attention. It may be an update, but it may also be malicious software. If adverts pop up or your home page has changed, see our [virus removal](/remocao-de-virus/) service.

## What if it gets hot?

A hot computer slows down to protect itself. If the fan is always at full speed, read our guide to [overheating laptops](/blog/portatil-a-aquecer/).

## What to avoid

Be wary of programs that promise to speed up your computer in one click. Many do nothing useful and some install adverts. And before reinstalling the system, make a backup and check that it opens on another device.

## Is it worth upgrading?

If the processor still copes well, an SSD or more memory can give the device several more years. Share the model and what you notice day to day when you request an assessment of your [computer](/reparacao-computador/) or [laptop](/reparacao-portatil/).""",
'faqs':[
{'q':'Formatar o computador resolve a lentidão?','a':'Pode ajudar quando a causa é software. Se o disco é antigo ou falta memória, a melhoria dura pouco. Descubra primeiro o que está no limite.','q_en':'Does reinstalling the system fix slowness?','a_en':'It can help when the cause is software. If the drive is old or memory is short, the improvement will not last. Find out first what is at its limit.'},
{'q':'Um SSD pode ser instalado em qualquer computador?','a':'Na maioria dos que usam disco rígido, sim. O formato varia com o modelo, por isso convém confirmar a referência antes de comprar a peça.','q_en':'Can an SSD be fitted to any computer?','a_en':'To most that use a hard drive, yes. The format varies by model, so check the reference before buying the part.'}]
},
{
'slug':'blog/portatil-a-aquecer','date':'2026-12-08','category':'Portátil','image':'/images/blog/aquecer.jpg',
'title':'Portátil a aquecer muito: causas e soluções','title_en':'Laptop overheating: causes and solutions',
'seo_title':'Portátil a aquecer muito? Causas, soluções e sinais de perigo','seo_title_en':'Laptop overheating? Causes, solutions and danger signs',
'seo_description':'Saídas de ar tapadas, pó na ventoinha e pasta térmica seca são as causas mais comuns. Saiba o que pode resolver em casa e quando parar.',
'seo_description_en':'Blocked vents, dust in the fan and dry thermal paste are the most common causes. Learn what you can fix at home and when to stop.',
'intro':'As causas mais comuns são saídas de ar tapadas, pó acumulado na ventoinha e pasta térmica seca. As duas primeiras podem melhorar com cuidados simples. Se a base estiver deformada, pare: pode ser a bateria.',
'intro_en':'The most common causes are blocked vents, dust in the fan and dry thermal paste. The first two can improve with simple care. If the base is bulging, stop: it may be the battery.',
'content':"""## Morno é normal, quente não

É normal um portátil aquecer com jogos, vídeo ou muitos separadores abertos. Não é normal ficar demasiado quente para o ter ao colo em tarefas leves, desligar-se sozinho ou ter a ventoinha no máximo logo ao ligar.

## O que pode fazer em casa

- **Superfície:** use-o numa mesa. Camas, sofás e mantas tapam as entradas de ar.
- **Saídas de ar:** com o portátil desligado, limpe o pó visível com um pincel seco.
- **Programas:** veja no Gestor de Tarefas ou no Monitor de Atividade o que está a usar o processador.
- **Atualizações:** instale as do sistema e as do fabricante, que podem corrigir o controlo da ventoinha.
- **Espaço:** deixe alguns centímetros livres atrás e dos lados.

## O que está dentro

Com o tempo, o pó forma uma camada junto ao dissipador e o ar deixa de passar. A pasta térmica, que leva o calor do processador para o metal, também seca. Uma limpeza interna com substituição da pasta resolve muitos casos em portáteis com alguns anos.

Este trabalho obriga a abrir o equipamento e a desligar a bateria. Num modelo muito compacto, é fácil danificar um cabo ou um clipe. Se não tem experiência, deixe-o para quem tenha as ferramentas certas.

## Sinais para parar de imediato

- A base ou o teclado estão levantados ou deformados.
- O painel tátil deixou de clicar sem razão aparente.
- Há cheiro a queimado ou um cheiro químico adocicado.

Nestes casos, desligue o portátil, não o carregue e leia o que fazer com uma [bateria inchada](/blog/bateria-inchada-o-que-fazer/).

## O calor gasta o equipamento

Para se proteger, o processador reduz a velocidade, e o portátil fica lento. A bateria envelhece mais depressa com temperaturas altas. Resolver o aquecimento cedo evita outras avarias.

## O que indicar na avaliação

Diga o modelo, a idade, em que situações aquece e se já foi limpo por dentro. Se notar [lentidão](/blog/computador-lento-o-que-fazer/), refira-o também. Com esta informação podemos orientar a [reparação do portátil](/reparacao-portatil/) ou do [MacBook](/reparacao-macbook/).""",
'content_en':"""## Warm is normal, hot is not

It is normal for a laptop to warm up with games, video or many open tabs. It is not normal for it to be too hot to hold on your lap during light tasks, to switch itself off or to run the fan at full speed as soon as it starts.

## What you can do at home

- **Surface:** use it on a table. Beds, sofas and blankets block the air intakes.
- **Vents:** with the laptop switched off, clear visible dust with a dry brush.
- **Programs:** check Task Manager or Activity Monitor to see what is using the processor.
- **Updates:** install system and manufacturer updates, which can correct fan control.
- **Space:** leave a few centimetres free behind and at the sides.

## What is inside

Over time, dust forms a layer next to the heatsink and air stops passing through. The thermal paste that carries heat from the processor to the metal also dries out. An internal clean with new paste solves many cases on laptops that are a few years old.

This means opening the device and disconnecting the battery. On a very slim model it is easy to damage a cable or clip. If you have no experience, leave it to someone with the right tools.

## Signs to stop immediately

- The base or keyboard is raised or deformed.
- The trackpad has stopped clicking for no clear reason.
- There is a burning smell or a sweet chemical smell.

In these cases switch off the laptop, do not charge it and read what to do about a [swollen battery](/blog/bateria-inchada-o-que-fazer/).

## Heat wears the device out

To protect itself, the processor slows down and the laptop becomes sluggish. The battery ages faster at high temperatures. Dealing with the heat early prevents other faults.

## What to include in your request

Give the model, its age, when it gets hot and whether it has ever been cleaned inside. If you notice [slowness](/blog/computador-lento-o-que-fazer/), mention that too. With this information we can advise on your [laptop](/reparacao-portatil/) or [MacBook](/reparacao-macbook/) repair.""",
'faqs':[
{'q':'Uma base de arrefecimento resolve?','a':'Ajuda um pouco, sobretudo se a base do portátil fica tapada. Não resolve pó acumulado no interior nem pasta térmica seca.','q_en':'Does a cooling pad fix it?','a_en':'It helps a little, especially if the base of the laptop gets covered. It does not fix internal dust or dry thermal paste.'},
{'q':'De quanto em quanto tempo se deve limpar o interior?','a':'Não há um prazo único. Quem tem animais, fuma ou usa o portátil em tecidos acumula pó mais depressa. Oriente-se pelo ruído da ventoinha e pela temperatura.','q_en':'How often should the inside be cleaned?','a_en':'There is no single answer. Pets, smoke and using the laptop on fabric build up dust faster. Go by fan noise and temperature.'}]
},
]
