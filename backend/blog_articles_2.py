"""Blog articles, part 2. Same text format as blog_articles_1.py."""

ARTICLES_2 = [
{
'slug':'blog/copia-de-seguranca-antes-de-reparar','date':'2026-12-09','category':'Dados','image':'/images/blog/copia.jpg',
'title':'Cópia de segurança antes de reparar: como fazer','title_en':'How to back up your device before a repair',
'seo_title':'Cópia de segurança antes de reparar: telemóvel e computador','seo_title_en':'Back up before a repair: phone and computer guide',
'seo_description':'Guia rápido para guardar fotografias, contactos e documentos antes de entregar o telemóvel ou computador para reparar. iPhone, Android, Windows e Mac.',
'seo_description_en':'Quick guide to saving photos, contacts and documents before handing over your phone or computer for repair. iPhone, Android, Windows and Mac.',
'intro':'Antes de entregar um equipamento, guarde uma cópia do que não quer perder e confirme que ela abre noutro aparelho. Uma reparação normal não apaga dados, mas nenhuma reparação está livre de imprevistos.',
'intro_en':'Before handing over a device, save a copy of anything you do not want to lose and check that it opens on another device. A normal repair does not erase data, but no repair is free of surprises.',
'content':"""## A regra 3-2-1

É uma regra simples, usada há muitos anos: três cópias dos ficheiros importantes, em dois suportes diferentes, com uma fora de casa. Na prática, pode ser o original no computador, uma cópia num disco externo e outra na nuvem.

## iPhone

Nas definições, toque no seu nome, entre em iCloud e escolha a cópia de segurança. Faça uma cópia manual e espere que termine. Se não tem espaço no iCloud, ligue o iPhone a um computador: no Mac pelo Finder, no Windows pela aplicação da Apple. Escolha a opção encriptada para incluir palavras-passe e dados de saúde.

## Android

Nas definições, procure a cópia de segurança do Google e execute-a. Ela guarda aplicações, contactos e definições, mas confirme as fotografias à parte, no Google Fotos. Copie também para o computador as pastas de transferências e documentos.

## WhatsApp

O WhatsApp tem a sua própria cópia, separada da do telemóvel. Abra as definições da aplicação, entre em conversas e faça a cópia manual. Veja a data para ter a certeza de que terminou.

## Windows e Mac

No Windows, copie a sua pasta de utilizador para um disco externo, sem esquecer a área de trabalho. No Mac, ligue um disco e use a Time Machine. Exporte também os favoritos do navegador, se não estiverem sincronizados.

## Confirme que funciona

- Abra noutro equipamento três ou quatro ficheiros de pastas diferentes.
- Veja se a fotografia mais recente está na cópia.
- Confirme que sabe a palavra-passe da conta onde guardou tudo.

## Antes de entregar

- Retire o cartão SIM e o cartão de memória.
- Anote o número de série ou o IMEI.
- Termine a sessão nas aplicações do banco.
- Pergunte se é preciso o código de desbloqueio e porquê. Nunca o escreva num formulário.

## Se já não consegue fazer a cópia

Se o ecrã está preto ou o equipamento não liga, diga isso logo no pedido. Há casos em que é possível salvar os ficheiros primeiro e reparar depois. Veja o serviço de [recuperação de dados](/recuperacao-de-dados/) e [como funciona a reparação](/como-funciona/).""",
'content_en':"""## The 3-2-1 rule

It is a simple rule that has been used for many years: three copies of important files, on two different types of storage, with one kept away from home. In practice that can be the original on your computer, a copy on an external drive and another in the cloud.

## iPhone

In settings, tap your name, open iCloud and choose backup. Run a manual backup and wait for it to finish. If you do not have enough iCloud space, connect the iPhone to a computer: use Finder on a Mac or Apple's app on Windows. Choose the encrypted option to include passwords and health data.

## Android

In settings, find Google backup and run it. It saves apps, contacts and settings, but check your photos separately in Google Photos. Also copy the downloads and documents folders to a computer.

## WhatsApp

WhatsApp has its own backup, separate from the phone's. Open the app settings, go to chats and run a manual backup. Check the date to make sure it finished.

## Windows and Mac

On Windows, copy your user folder to an external drive and do not forget the desktop. On a Mac, connect a drive and use Time Machine. Export your browser bookmarks too if they are not synced.

## Check that it works

- Open three or four files from different folders on another device.
- See whether your most recent photo is in the backup.
- Make sure you know the password for the account where everything is saved.

## Before handing it over

- Remove the SIM card and memory card.
- Write down the serial number or IMEI.
- Sign out of banking apps.
- Ask whether the unlock code is needed, and why. Never write it in a form.

## If you can no longer make a backup

If the screen is black or the device will not turn on, say so in your request. In some cases the files can be saved first and the repair done afterwards. See our [data recovery](/recuperacao-de-dados/) service and [how repair works](/como-funciona/).""",
'faqs':[
{'q':'A reparação do ecrã ou da bateria apaga os dados?','a':'Em regra, não. O armazenamento está na placa principal e não é mexido nessas reparações. Mesmo assim, faça a cópia, porque pode surgir um imprevisto.','q_en':'Does a screen or battery repair erase data?','a_en':'As a rule, no. Storage is on the main board and is not touched in these repairs. Make a backup anyway, because something unexpected can happen.'},
{'q':'De quanto em quanto tempo devo fazer cópias?','a':'Pense em quantos dias de ficheiros aceita perder. Para fotografias e trabalho, uma cópia automática diária é o mais seguro.','q_en':'How often should I back up?','a_en':'Think about how many days of files you could accept losing. For photos and work, an automatic daily backup is the safest.'}]
},
{
'slug':'blog/disco-externo-nao-e-reconhecido','date':'2026-12-10','category':'Dados','image':'/images/blog/disco.jpg',
'title':'O disco externo não é reconhecido: o que fazer sem perder dados','title_en':'External drive not recognised: what to do without losing data',
'seo_title':'Disco externo não reconhecido? O que fazer sem perder dados','seo_title_en':'External drive not recognised? What to do without losing data',
'seo_description':'O computador não vê o disco externo? Teste cabo, porta e letra da unidade, e nunca aceite formatar antes de salvar os ficheiros.',
'seo_description_en':'Computer not seeing your external drive? Test the cable, port and drive letter, and never agree to format before saving your files.',
'intro':'Se o Windows pedir para formatar o disco, recuse. Teste primeiro outro cabo e outro computador: muitas vezes o problema está aí. Se ouvir estalidos, desligue o disco e não volte a ligá-lo.',
'intro_en':'If Windows asks you to format the drive, say no. First test another cable and another computer: the problem is often there. If you hear clicking, unplug the drive and do not connect it again.',
'content':"""## Escute antes de tentar

Encoste o ouvido ao disco quando o liga. Um zumbido suave é normal num disco rígido. Estalidos repetidos, apitos ou um motor que arranca e para são sinais de problema mecânico. Nesse caso, cada tentativa pode piorar o estado do disco. Desligue-o.

## Verificações seguras

- **Cabo:** troque-o. É a causa mais frequente e a mais barata.
- **Porta:** ligue diretamente ao computador, sem extensões nem hubs.
- **Energia:** alguns discos precisam de transformador próprio. Confirme se a luz acende.
- **Outro computador:** se lá funcionar, o disco está bem.

## Ver se o sistema o deteta

No Windows, clique com o botão direito no menu Iniciar e abra a Gestão de Discos. Se o disco aparece sem letra, atribuir uma pode resolver. Se aparece como RAW ou não alocado, os ficheiros podem ainda existir, mas a estrutura que os organiza está danificada.

No Mac, abra o Utilitário de Disco. Se o disco aparece a cinzento, tente montá-lo. Evite a opção de apagar, que elimina o conteúdo.

## O que não deve fazer

- Aceitar a mensagem que pede para formatar.
- Correr ferramentas de reparação, como o chkdsk, num disco com ficheiros importantes sem cópia. Podem alterar os dados para corrigir a estrutura.
- Guardar ficheiros recuperados no mesmo disco.
- Abrir o disco em casa. Uma partícula de pó basta para riscar a superfície.
- Pôr o disco no congelador. É um truque antigo que provoca condensação.

## Se o disco abre, mas devagar

Copie primeiro o que é insubstituível e só depois o resto. Um disco que demora muito a abrir pastas pode estar a falhar. Não perca tempo a organizar: copie.

## Pen USB e cartões de memória

As regras são as mesmas. Se a ficha dobrou ou a pen aquece, não insista. Nos cartões, confirme se a patilha de bloqueio não está ativa.

## Quando pedir ajuda

Se há ruídos, se o disco caiu ou se os ficheiros não têm cópia, pare e peça uma avaliação. Na página de [recuperação de dados](/recuperacao-de-dados/) explicamos que informação ajuda. Nem tudo se recupera, mas parar cedo aumenta as hipóteses.""",
'content_en':"""## Listen before you try

Put your ear to the drive when you connect it. A soft hum is normal on a hard drive. Repeated clicking, beeping or a motor that starts and stops are signs of a mechanical problem. In that case every attempt can make things worse. Unplug it.

## Safe checks

- **Cable:** change it. It is the most common cause and the cheapest.
- **Port:** connect directly to the computer, without extensions or hubs.
- **Power:** some drives need their own adapter. Check that the light comes on.
- **Another computer:** if it works there, the drive is fine.

## See whether the system detects it

On Windows, right-click the Start menu and open Disk Management. If the drive appears without a letter, assigning one may fix it. If it shows as RAW or unallocated, the files may still exist, but the structure that organises them is damaged.

On a Mac, open Disk Utility. If the drive is greyed out, try mounting it. Avoid the erase option, which deletes the contents.

## What not to do

- Accept the message asking you to format.
- Run repair tools such as chkdsk on a drive with important files and no backup. They may change data to fix the structure.
- Save recovered files to the same drive.
- Open the drive at home. A speck of dust is enough to scratch the surface.
- Put the drive in the freezer. It is an old trick that causes condensation.

## If the drive opens, but slowly

Copy what cannot be replaced first and the rest afterwards. A drive that takes a long time to open folders may be failing. Do not waste time organising: copy.

## USB sticks and memory cards

The same rules apply. If the plug is bent or the stick gets hot, do not insist. On cards, check that the lock switch is not on.

## When to ask for help

If there are noises, the drive was dropped or the files have no backup, stop and request an assessment. Our [data recovery](/recuperacao-de-dados/) page explains what information helps. Not everything can be recovered, but stopping early improves the odds.""",
'faqs':[
{'q':'O Windows diz que tenho de formatar o disco. Perdi os ficheiros?','a':'Não necessariamente. A mensagem indica que o sistema não consegue ler a estrutura do disco. Cancele, não grave nada e peça uma avaliação.','q_en':'Windows says I must format the drive. Have I lost my files?','a_en':'Not necessarily. The message means the system cannot read the structure of the drive. Cancel, do not write anything to it and request an assessment.'},
{'q':'Posso usar um programa de recuperação?','a':'Só se o disco não fizer ruídos e os ficheiros não forem críticos. Instale o programa no computador, nunca no disco afetado, e guarde os resultados noutro local.','q_en':'Can I use recovery software?','a_en':'Only if the drive makes no noise and the files are not critical. Install the program on the computer, never on the affected drive, and save results elsewhere.'}]
},
{
'slug':'blog/comprar-telemovel-usado-o-que-verificar','date':'2026-12-11','category':'Conselhos','image':'/images/blog/usado.jpg',
'title':'Comprar um telemóvel usado: 9 coisas a verificar','title_en':'Buying a used phone: 9 things to check',
'seo_title':'Comprar telemóvel usado: 9 coisas a verificar antes de pagar','seo_title_en':'Buying a used phone: 9 checks before you pay',
'seo_description':'IMEI, contas bloqueadas, bateria, ecrã e garantia: a lista do que deve verificar num telemóvel usado ou recondicionado antes de pagar.',
'seo_description_en':'IMEI, locked accounts, battery, screen and warranty: what to check on a used or refurbished phone before you pay.',
'intro':'Antes de pagar, confirme duas coisas: que o IMEI não está bloqueado e que o telemóvel não está preso à conta do dono anterior. Um equipamento com qualquer destes problemas pode não servir para nada.',
'intro_en':'Before you pay, confirm two things: that the IMEI is not blocked and that the phone is not tied to the previous owner\'s account. A device with either problem may be useless.',
'content':"""## 1. O IMEI

Marque *#06# no telemóvel e compare o número com o da caixa e o da fatura. Antes de comprar, confirme junto da sua operadora se o equipamento não está bloqueado por furto ou perda.

## 2. A conta do dono anterior

Num iPhone, o bloqueio de ativação mantém o telemóvel ligado à conta Apple. Num Android, a proteção de reposição pede a conta Google antiga. Peça ao vendedor para terminar a sessão e repor o telemóvel à sua frente. Se ele não o conseguir fazer, não compre.

## 3. A bateria

No iPhone, veja a capacidade máxima nas definições. Em muitos Android, há informação semelhante ou uma aplicação da marca. Uma bateria gasta não é motivo para recusar, mas conta para o preço, porque vai ter de a [substituir](/blog/quando-substituir-bateria-iphone/).

## 4. O ecrã

Abra uma imagem branca e outra preta. Procure manchas, linhas e zonas mais amarelas. Arraste um ícone por todo o ecrã para testar o toque.

## 5. Câmaras, som e rede

- Tire uma fotografia e grave um vídeo com cada câmara.
- Faça uma chamada com o seu cartão.
- Teste o altifalante, o microfone, o Wi-Fi e o Bluetooth.

## 6. Porta de carga e botões

Ligue um carregador e veja se a ficha fica firme. Experimente todos os botões e o leitor de impressões digitais ou o reconhecimento facial.

## 7. Sinais de água ou de reparação

Muitos telemóveis têm um indicador de líquidos na ranhura do cartão SIM, que muda para vermelho. Molduras desalinhadas e parafusos riscados mostram que já foi aberto. Uma reparação anterior não é um problema, desde que o digam.

## 8. As atualizações

Veja até quando o modelo recebe atualizações de segurança. Um preço baixo perde o interesse se o suporte terminar daqui a poucos meses.

## 9. A garantia e a fatura

Em Portugal, um equipamento vendido por uma loja como recondicionado tem três anos de garantia legal. Se for vendido como usado, o prazo pode ser reduzido para 18 meses, mas só com o seu acordo. Entre particulares, estas regras não se aplicam. Explicamos tudo em [garantia e reparação](/blog/garantia-e-reparacao-direitos-em-portugal/).

## Já comprou e encontrou um problema?

Descreva-o e indique o modelo. Um conector, uma bateria ou um ecrã costumam ter solução. Comece pela página de [reparação de smartphones](/reparacao-smartphone/).""",
'content_en':"""## 1. The IMEI

Dial *#06# on the phone and compare the number with the one on the box and the invoice. Before buying, check with your network operator that the device is not blocked because of theft or loss.

## 2. The previous owner's account

On an iPhone, Activation Lock keeps the phone tied to the Apple account. On Android, reset protection asks for the old Google account. Ask the seller to sign out and reset the phone in front of you. If they cannot, do not buy it.

## 3. The battery

On an iPhone, check maximum capacity in settings. Many Android phones show something similar or have a brand app for it. A worn battery is no reason to refuse, but it should count towards the price, because you will need to [replace it](/blog/quando-substituir-bateria-iphone/).

## 4. The screen

Open a white image and a black one. Look for stains, lines and yellowish areas. Drag an icon across the whole screen to test touch.

## 5. Cameras, sound and network

- Take a photo and record a video with each camera.
- Make a call with your own SIM card.
- Test the speaker, microphone, Wi-Fi and Bluetooth.

## 6. Charging port and buttons

Connect a charger and see whether the plug sits firmly. Try every button and the fingerprint reader or face recognition.

## 7. Signs of water or repair

Many phones have a liquid indicator in the SIM slot that turns red. Misaligned frames and scratched screws show that it has been opened. An earlier repair is not a problem, as long as they tell you.

## 8. Updates

Check how long the model will receive security updates. A low price loses its appeal if support ends in a few months.

## 9. Warranty and invoice

In Portugal, a device sold by a shop as refurbished has a three-year legal guarantee. If it is sold as used, the period can be reduced to 18 months, but only with your agreement. These rules do not apply to private sales. We explain it all in [warranty and repair](/blog/garantia-e-reparacao-direitos-em-portugal/).

## Already bought it and found a problem?

Describe it and give the model. A charging port, battery or screen can usually be fixed. Start with our [smartphone repair](/reparacao-smartphone/) page.""",
'faqs':[
{'q':'Qual é a diferença entre usado e recondicionado?','a':'Um usado é vendido no estado em que está. Um recondicionado foi verificado e, se necessário, reparado antes da venda, e isso tem de constar da fatura.','q_en':'What is the difference between used and refurbished?','a_en':'A used phone is sold as it is. A refurbished one was checked and, if needed, repaired before sale, and the invoice has to say so.'},
{'q':'É seguro comprar a um particular?','a':'Pode ser, se verificar o IMEI e a conta e testar o telemóvel pessoalmente. Peça a fatura original e guarde o contacto do vendedor.','q_en':'Is it safe to buy from a private seller?','a_en':'It can be, if you check the IMEI and the account and test the phone in person. Ask for the original invoice and keep the seller\'s contact details.'}]
},
{
'slug':'blog/bateria-inchada-o-que-fazer','date':'2026-12-12','category':'Segurança','image':'/images/blog/bateria.jpg',
'title':'Bateria inchada: o que fazer e o que nunca fazer','title_en':'Swollen battery: what to do and what never to do',
'seo_title':'Bateria inchada no telemóvel ou portátil: o que fazer já','seo_title_en':'Swollen phone or laptop battery: what to do now',
'seo_description':'Uma bateria inchada pode incendiar-se. Desligue, não carregue, não fure e afaste de materiais inflamáveis. Saiba reconhecer os sinais e onde entregar.',
'seo_description_en':'A swollen battery can catch fire. Switch off, do not charge, do not puncture and keep away from anything flammable. Learn the signs and where to take it.',
'intro':'Pare de usar o equipamento, desligue-o e não o carregue. Não carregue na tampa para a fechar e não fure a bateria. Se houver fumo, calor forte ou chama, afaste-se e ligue 112.',
'intro_en':'Stop using the device, switch it off and do not charge it. Do not press the cover back down and do not puncture the battery. If there is smoke, strong heat or flames, move away and call 112.',
'content':"""## Como reconhecer

- O ecrã ou a tampa levantam-se de um dos lados.
- O telemóvel abana quando está pousado numa mesa.
- O painel tátil do portátil fica alto ou deixa de clicar.
- A base do portátil já não assenta.
- Existe um cheiro químico ou adocicado.

## Porque acontece

As baterias de iões de lítio libertam gás quando se degradam. A idade, o calor, uma queda, líquidos ou um carregador inadequado podem acelerar o processo. O gás fica preso no invólucro, que incha. A bateria pode continuar a funcionar, e é isso que leva muita gente a ignorar o problema.

## O que fazer agora

- Retire o carregador e desligue o equipamento.
- Coloque-o numa superfície que não arda, como azulejo ou pedra, longe de tecidos e papel.
- Deixe-o num local arejado, à sombra, fora do alcance de crianças e animais.
- Não o leve no bolso nem o deixe dentro do carro ao sol.

## O que nunca deve fazer

- Furar, dobrar ou espremer a bateria para sair o gás.
- Pô-la no congelador ou em água.
- Carregar só mais uma vez para salvar ficheiros.
- Deitá-la no lixo comum ou no ecoponto amarelo.
- Enviar o equipamento por correio sem confirmar as regras de transporte.

## E os meus dados?

A tentação de ligar o equipamento para fazer uma cópia é grande. Não o faça. Os ficheiros não estão na bateria e, em regra, continuam no equipamento depois de ela ser substituída. Diga que a cópia é importante quando pedir ajuda.

## Onde entregar a bateria usada

As baterias vão para pontos de recolha próprios. Em Portugal, entidades como o Electrão, a ERP Portugal e a E-Cycle têm redes de recolha. Se estiver inchada, avise antes de a entregar, porque pode ser preciso um recipiente especial.

## Reparar o equipamento

Na maioria dos casos, o equipamento volta a funcionar com uma bateria nova, desde que o ecrã e a placa não tenham sido danificados pela pressão. Indique o modelo e o que observa no pedido de reparação do [iPhone](/reparacao-iphone/bateria/), do [smartphone](/reparacao-smartphone/) ou do [portátil](/reparacao-portatil/).""",
'content_en':"""## How to recognise it

- The screen or cover lifts on one side.
- The phone rocks when placed on a table.
- The laptop trackpad sits high or stops clicking.
- The base of the laptop no longer sits flat.
- There is a chemical or sweet smell.

## Why it happens

Lithium-ion batteries release gas as they degrade. Age, heat, a drop, liquid or an unsuitable charger can speed this up. The gas is trapped in the casing, which swells. The battery may keep working, and that is why many people ignore the problem.

## What to do now

- Unplug the charger and switch the device off.
- Put it on a surface that does not burn, such as tile or stone, away from fabric and paper.
- Leave it somewhere ventilated and shaded, out of reach of children and pets.
- Do not carry it in your pocket or leave it in a car in the sun.

## What you should never do

- Puncture, bend or squeeze the battery to let the gas out.
- Put it in the freezer or in water.
- Charge it just once more to save files.
- Throw it in general waste or in the yellow recycling bin.
- Post the device without checking the transport rules.

## What about my data?

It is tempting to turn the device on to make a backup. Do not. Files are not stored in the battery and, as a rule, are still on the device after it is replaced. Say that your data matters when you ask for help.

## Where to take the used battery

Batteries go to dedicated collection points. In Portugal, organisations such as Electrão, ERP Portugal and E-Cycle run collection networks. If it is swollen, tell them before you hand it over, because a special container may be needed.

## Repairing the device

In most cases the device works again with a new battery, as long as the pressure has not damaged the screen or board. Give the model and what you can see in your [iPhone](/reparacao-iphone/bateria/), [smartphone](/reparacao-smartphone/) or [laptop](/reparacao-portatil/) repair request.""",
'faqs':[
{'q':'Uma bateria inchada pode voltar ao normal?','a':'Não. O inchaço é sinal de degradação interna e não é reversível. A bateria tem de ser substituída, mesmo que o equipamento pareça funcionar.','q_en':'Can a swollen battery go back to normal?','a_en':'No. Swelling is a sign of internal damage and cannot be reversed. The battery has to be replaced, even if the device seems to work.'},
{'q':'Posso substituir a bateria em casa?','a':'Com uma bateria inchada, não é aconselhável. Retirá-la exige descolar uma peça frágil que se pode incendiar se for furada.','q_en':'Can I replace the battery at home?','a_en':'Not with a swollen one. Removing it means prying off a fragile part that can catch fire if punctured.'}]
},
{
'slug':'blog/garantia-e-reparacao-direitos-em-portugal','date':'2026-12-13','category':'Direitos','image':'/images/blog/garantia.jpg',
'title':'Garantia e reparação: os seus direitos em Portugal','title_en':'Warranty and repair: your rights in Portugal',
'seo_title':'Garantia de telemóveis e computadores em Portugal: direitos','seo_title_en':'Phone and computer warranty in Portugal: your rights',
'seo_description':'Três anos de garantia legal, mais seis meses por reparação e regras próprias para usados. Veja o que a lei portuguesa diz e o que ainda falta.',
'seo_description_en':'Three years of legal guarantee, six more months per repair and specific rules for used goods. See what Portuguese law says and what is still missing.',
'intro':'Em Portugal, um telemóvel ou computador comprado a um profissional tem três anos de garantia legal. Cada reparação feita ao abrigo dessa garantia acrescenta seis meses, até ao limite de quatro reparações.',
'intro_en':'In Portugal, a phone or computer bought from a business has a three-year legal guarantee. Each repair carried out under that guarantee adds six months, up to a limit of four repairs.',
'content':"""## O que diz a lei

As regras estão no Decreto-Lei n.º 84/2021 e aplicam-se às compras feitas desde 1 de janeiro de 2022 por consumidores a profissionais.

- **Equipamentos novos:** três anos.
- **Recondicionados:** três anos, e a fatura tem de indicar essa condição.
- **Usados:** três anos, que podem ser reduzidos para 18 meses se ambas as partes concordarem.

## Quem tem de provar o defeito

Nos equipamentos novos e recondicionados, se o defeito aparecer nos primeiros dois anos, presume-se que já existia na entrega. No terceiro ano, é o consumidor que tem de o demonstrar. Se acordou uma garantia de 18 meses para um usado, essa presunção dura um ano.

## O que a garantia não cobre

A garantia legal protege contra defeitos, não contra acidentes. Um ecrã partido numa queda ou danos por água ficam, em regra, fora. O mesmo acontece com o desgaste normal. Um seguro pode cobrir estes casos, mas é um contrato à parte.

## Reparar fora da marca anula a garantia?

Não de forma automática. Mas se a avaria resultar dessa intervenção, o vendedor pode recusar essa parte. Enquanto o equipamento está em garantia e o problema é um defeito, contacte primeiro quem o vendeu. É o caminho mais simples e não tem custos para si.

## Uma reparação paga também tem proteção

Uma reparação contratada fora da garantia é uma prestação de serviços. Peça sempre por escrito o que foi feito, as peças usadas e a garantia aplicável. Guarde a fatura.

## O novo direito à reparação

A União Europeia aprovou a Diretiva (UE) 2024/1799, que obriga os fabricantes de certos produtos, incluindo telemóveis e tablets, a repará-los mesmo depois da garantia. Portugal devia tê-la passado para a lei nacional até 31 de julho de 2026. Não o fez a tempo e, em setembro, a Comissão Europeia abriu um processo por esse motivo. Confirme o estado atual no Portal do Consumidor antes de invocar estas regras.

## Se houver um conflito

- Reclame por escrito e guarde uma cópia.
- Use o Livro de Reclamações, que também existe online.
- Contacte um centro de arbitragem de conflitos de consumo.

Este artigo é informação geral e não substitui aconselhamento jurídico. Para perceber o que é um defeito e o que é um dano, veja [como funciona a nossa avaliação](/como-funciona/) ou leia [reparar ou comprar novo](/blog/reparar-ou-comprar-telemovel-novo/).""",
'content_en':"""## What the law says

The rules are in Decree-Law 84/2021 and apply to purchases made since 1 January 2022 by consumers from businesses.

- **New devices:** three years.
- **Refurbished:** three years, and the invoice must state that condition.
- **Used:** three years, which can be reduced to 18 months if both sides agree.

## Who has to prove the defect

For new and refurbished devices, a defect that appears in the first two years is presumed to have existed on delivery. In the third year, the consumer has to show it. If you agreed an 18-month guarantee for a used device, that presumption lasts one year.

## What the guarantee does not cover

The legal guarantee protects against defects, not accidents. A screen broken in a fall or water damage is usually excluded. So is normal wear. Insurance may cover these cases, but it is a separate contract.

## Does repairing outside the brand void the guarantee?

Not automatically. But if the fault results from that work, the seller can refuse that part. While the device is under guarantee and the problem is a defect, contact the seller first. It is the simplest route and free of charge for you.

## A paid repair is protected too

A repair you pay for outside the guarantee is a service. Always ask in writing for what was done, the parts used and the warranty that applies. Keep the invoice.

## The new right to repair

The European Union approved Directive (EU) 2024/1799, which requires manufacturers of certain products, including phones and tablets, to repair them even after the guarantee ends. Portugal should have adopted it into national law by 31 July 2026. It did not do so in time and, in September, the European Commission opened proceedings over it. Check the current position on the Portal do Consumidor before relying on these rules.

## If there is a dispute

- Complain in writing and keep a copy.
- Use the Livro de Reclamações (complaints book), which also exists online.
- Contact a consumer dispute arbitration centre.

This article is general information and does not replace legal advice. To understand what counts as a defect or as damage, see [how our assessment works](/como-funciona/) or read [repair or buy new](/blog/reparar-ou-comprar-telemovel-novo/).""",
'faqs':[
{'q':'A bateria está coberta pela garantia de três anos?','a':'Um defeito da bateria, sim. A perda gradual de capacidade pelo uso é considerada desgaste normal e, em regra, não está coberta.','q_en':'Is the battery covered by the three-year guarantee?','a_en':'A battery defect is. Gradual loss of capacity through use is considered normal wear and is usually not covered.'},
{'q':'Perdi a fatura. Perco a garantia?','a':'Não necessariamente. Pode provar a compra de outras formas, como o extrato bancário ou a fatura associada ao seu NIF no portal das Finanças.','q_en':'I lost the invoice. Do I lose the guarantee?','a_en':'Not necessarily. You can prove the purchase in other ways, such as a bank statement or the invoice linked to your NIF on the tax portal.'}]
},
{
'slug':'blog/tablet-nao-liga','date':'2026-12-14','category':'Tablet','image':'/images/blog/tablet.jpg',
'title':'O tablet não liga: o que experimentar antes de pedir ajuda','title_en':'Tablet will not turn on: what to try before asking for help',
'seo_title':'Tablet não liga? O que experimentar em 10 minutos','seo_title_en':'Tablet will not turn on? What to try in 10 minutes',
'seo_description':'Bateria totalmente descarregada, sistema bloqueado ou ecrã avariado? Siga estes passos para iPad e tablets Android antes de pedir uma reparação.',
'seo_description_en':'Fully drained battery, frozen system or faulty screen? Follow these steps for iPad and Android tablets before requesting a repair.',
'intro':'Um tablet guardado na gaveta durante semanas está, quase sempre, apenas sem bateria. Ligue-o ao carregador original durante uma hora e force o reinício antes de pensar numa avaria.',
'intro_en':'A tablet left in a drawer for weeks is almost always just out of battery. Connect it to its original charger for an hour and force a restart before assuming it is broken.',
'content':"""## 1. Carregue-o a sério

Os tablets têm baterias grandes e muitos carregadores de telemóvel antigos não chegam. Use o carregador do tablet ou um de potência igual, ligado à parede, e espere pelo menos uma hora. Depois de uma descarga completa, o ecrã pode ficar preto durante muito tempo.

## 2. Force o reinício

- **iPad sem botão principal:** prima e solte rapidamente o botão de volume mais próximo do botão superior, depois o outro botão de volume, e mantenha o botão superior até surgir o logótipo.
- **iPad com botão principal:** mantenha premidos esse botão e o superior ao mesmo tempo, até aparecer o logótipo.
- **Android:** na maioria dos modelos, mantenha os botões de ligar e de baixar o volume entre 10 e 20 segundos.

Forçar o reinício não apaga os seus ficheiros.

## 3. Ecrã preto ou tablet desligado?

Ligue o carregador e escute. Se ouvir um som ou sentir vibração, o tablet está ligado e o problema pode ser o ecrã. Aponte uma lanterna ao ecrã na diagonal: se vir uma imagem muito escura, a falha está na iluminação.

## 4. Fica no logótipo?

Se o tablet arranca e não passa do logótipo, o sistema pode estar danificado. É possível reinstalá-lo através de um computador. Em muitos casos, isso apaga os dados. Se não tem cópia, pare aqui e peça ajuda.

## 5. Veja a porta de carga

Os tablets das crianças costumam ter a porta danificada ou com migalhas. Observe com uma luz. Se a ficha abana, o conector pode precisar de ser substituído. As regras são as mesmas do nosso guia sobre [telemóveis que não carregam](/blog/telemovel-nao-carrega/).

## Quando parar

- O ecrã ou a tampa estão levantados. Pode ser uma [bateria inchada](/blog/bateria-inchada-o-que-fazer/).
- O tablet esteve em contacto com líquidos.
- Aquece muito quando o liga ao carregador.

## Compensa reparar?

Num tablet recente, trocar a bateria ou o conector costuma compensar. Num modelo antigo, sem atualizações, o custo do ecrã pode não fazer sentido. Indique o modelo exato, que está na parte de trás ou na caixa, e peça uma avaliação do seu [tablet](/reparacao-tablet/).""",
'content_en':"""## 1. Charge it properly

Tablets have large batteries and many old phone chargers are not enough. Use the tablet's own charger or one of the same power, plugged into the wall, and wait at least an hour. After a complete discharge the screen can stay black for a long time.

## 2. Force a restart

- **iPad without a Home button:** quickly press and release the volume button nearest the top button, then the other volume button, and hold the top button until the logo appears.
- **iPad with a Home button:** hold that button and the top button together until the logo appears.
- **Android:** on most models, hold the power and volume down buttons for 10 to 20 seconds.

Forcing a restart does not erase your files.

## 3. Black screen or no power?

Connect the charger and listen. If you hear a sound or feel a vibration, the tablet is on and the problem may be the screen. Shine a torch at the screen at an angle: if you see a very dark image, the backlight has failed.

## 4. Stuck on the logo?

If the tablet starts but does not get past the logo, the system may be damaged. It can be reinstalled from a computer. In many cases this erases the data. If you have no backup, stop here and ask for help.

## 5. Check the charging port

Children's tablets often have a damaged port or crumbs inside it. Look with a light. If the plug wobbles, the port may need replacing. The same rules apply as in our guide to [phones that will not charge](/blog/telemovel-nao-carrega/).

## When to stop

- The screen or cover is lifting. It may be a [swollen battery](/blog/bateria-inchada-o-que-fazer/).
- The tablet has been in contact with liquid.
- It gets very hot when connected to the charger.

## Is it worth repairing?

On a recent tablet, replacing the battery or charging port is usually worth it. On an old model without updates, the cost of a screen may not make sense. Give the exact model, which is on the back or the box, and request an assessment of your [tablet](/reparacao-tablet/).""",
'faqs':[
{'q':'Quanto tempo demora um tablet descarregado a dar sinal?','a':'Pode ir de alguns minutos a perto de uma hora, conforme o modelo, o carregador e o tempo que esteve sem carga.','q_en':'How long does a drained tablet take to show signs of life?','a_en':'From a few minutes to about an hour, depending on the model, the charger and how long it was left without charge.'},
{'q':'O tablet liga ao computador, mas o ecrã fica preto. O que é?','a':'É provável que o equipamento funcione e que o ecrã, ou a sua ligação interna, tenha falhado. Aproveite para copiar os ficheiros antes da reparação.','q_en':'The tablet connects to a computer but the screen is black. What is it?','a_en':'The device probably works and the screen or its internal connection has failed. Take the chance to copy your files before the repair.'}]
},
{
'slug':'blog/telemovel-antigo-vender-doar-reciclar','date':'2026-12-15','category':'Conselhos','image':'/images/blog/reciclar.jpg',
'title':'O que fazer ao telemóvel antigo: vender, doar ou reciclar','title_en':'What to do with your old phone: sell, donate or recycle',
'seo_title':'Telemóvel antigo: como vender, doar ou reciclar em Portugal','seo_title_en':'Old phone: how to sell, donate or recycle it in Portugal',
'seo_description':'Vai receber um telemóvel novo no Natal? Veja como guardar os dados, apagar o antigo em segurança e onde o entregar para reciclar em Portugal.',
'seo_description_en':'Getting a new phone for Christmas? See how to save your data, erase the old one safely and where to recycle it in Portugal.',
'intro':'Primeiro passe os seus dados, depois termine a sessão nas contas e só no fim reponha o telemóvel. Com o equipamento limpo, pode vendê-lo, dá-lo a alguém ou entregá-lo num ponto de recolha.',
'intro_en':'First move your data, then sign out of your accounts and only then reset the phone. Once it is clean, you can sell it, give it to someone or take it to a collection point.',
'content':"""## Antes de tudo, os dados

Configure o telemóvel novo com o antigo ainda a funcionar. Confirme fotografias, contactos e conversas. Verifique se as aplicações do banco e de autenticação já estão ativas no novo, porque algumas precisam do antigo para confirmar a mudança. Se mudou de sistema, siga o guia para [passar dados do Android para o iPhone](/blog/passar-dados-android-para-iphone/).

## Como apagar em segurança

- **iPhone:** termine a sessão na conta Apple e, nas definições, escolha apagar conteúdo e definições.
- **Android:** remova a conta Google e depois reponha os dados de fábrica.
- Retire o cartão SIM e o cartão de memória. Apague o eSIM, se tiver um.
- Desemparelhe o relógio e os auriculares.

Terminar a sessão é essencial. Sem esse passo, o próximo dono não consegue usar o telemóvel.

## Vender

Um telemóvel vende-se melhor limpo, com carga, com a caixa e com fatura. Diga a verdade sobre riscos e reparações. Se só o ecrã ou a bateria estão em mau estado, peça um orçamento antes: por vezes, a [reparação](/reparacao-smartphone/) paga-se com a diferença de preço.

## Dar uma segunda vida

- Para um familiar que só precisa de chamadas e mensagens.
- Como câmara de vigilância ou comando da televisão.
- Para uma associação da sua zona. Pergunte antes se aceita equipamentos usados.

Se for para uma criança ou para alguém menos habituado, confirme que o modelo ainda recebe atualizações.

## Reciclar em Portugal

Se já não tem arranjo, não o deite no lixo nem no ecoponto amarelo. A bateria de lítio pode incendiar-se no camião ou na triagem. Entregue-o:

- Na loja onde comprou o novo, que recebe o antigo sem custos.
- Num ponto de recolha do Electrão, da ERP Portugal ou da E-Cycle.
- No ecocentro do seu município.

Os sites destas entidades indicam os locais mais próximos.

## E se não liga?

Um telemóvel que não liga continua a ter os seus dados. Não o venda para peças sem pensar nisso. Se lá estão fotografias que não tem noutro lado, veja primeiro a [recuperação de dados](/recuperacao-de-dados/).""",
'content_en':"""## Data first

Set up the new phone while the old one still works. Check photos, contacts and chats. Make sure banking and authentication apps are already active on the new one, because some need the old phone to confirm the change. If you switched systems, follow the guide to [moving data from Android to iPhone](/blog/passar-dados-android-para-iphone/).

## How to erase it safely

- **iPhone:** sign out of the Apple account and, in settings, choose to erase content and settings.
- **Android:** remove the Google account and then do a factory reset.
- Take out the SIM card and memory card. Delete the eSIM if you have one.
- Unpair your watch and earphones.

Signing out is essential. Without that step, the next owner cannot use the phone.

## Sell it

A phone sells better clean, charged, with its box and an invoice. Be honest about scratches and repairs. If only the screen or battery is in poor condition, get a quote first: sometimes the [repair](/reparacao-smartphone/) pays for itself in the price difference.

## Give it a second life

- For a relative who only needs calls and messages.
- As a security camera or TV remote.
- For a local charity. Ask first whether they accept used devices.

If it is for a child or someone less used to technology, check that the model still receives updates.

## Recycling in Portugal

If it cannot be repaired, do not put it in general waste or the yellow recycling bin. The lithium battery can catch fire in the truck or at the sorting plant. Take it to:

- The shop where you bought the new one, which takes the old one free of charge.
- A collection point run by Electrão, ERP Portugal or E-Cycle.
- Your municipality's recycling centre.

These organisations' websites show the nearest locations.

## What if it does not turn on?

A phone that will not turn on still holds your data. Do not sell it for parts without thinking about that. If it has photos you do not have anywhere else, look at [data recovery](/recuperacao-de-dados/) first.""",
'faqs':[
{'q':'Repor de fábrica apaga mesmo tudo?','a':'Nos telemóveis atuais, que têm a memória encriptada, sim: os dados deixam de poder ser lidos. Retire também o cartão de memória, que não é apagado da mesma forma.','q_en':'Does a factory reset really erase everything?','a_en':'On current phones, which have encrypted storage, yes: the data can no longer be read. Remove the memory card too, as it is not erased in the same way.'},
{'q':'Posso pôr um telemóvel avariado no ecoponto?','a':'Não. Os ecopontos comuns não recebem equipamentos elétricos. Use um ponto de recolha próprio, uma loja ou o ecocentro.','q_en':'Can I put a broken phone in a street recycling bin?','a_en':'No. Ordinary recycling bins do not take electrical equipment. Use a dedicated collection point, a shop or the recycling centre.'}]
},
]
