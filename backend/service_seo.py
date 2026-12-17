"""Search titles, descriptions and page texts for the service pages.

Applied once by seed.apply_seo(). Texts edited in the admin panel are never overwritten:
content is replaced only while it is still the original starting text.
"""

def _s(title, title_en, desc, desc_en, content='', content_en=''):
    return {'seo_title': title, 'seo_title_en': title_en, 'seo_description': desc, 'seo_description_en': desc_en, 'content': content, 'content_en': content_en}

SERVICE_SEO = {
'reparacao-iphone': _s(
 'Reparação de iPhone em Portugal: ecrã, bateria e carga', 'iPhone repair in Portugal: screen, battery and charging',
 'Ecrã partido, bateria gasta, câmara ou conector de carga? Peça um orçamento para reparar o seu iPhone. Só avançamos com a sua aprovação.',
 'Cracked screen, worn battery, camera or charging port? Request a quote to repair your iPhone. We only go ahead with your approval.',
 """## As reparações de iPhone mais pedidas

- [Ecrã partido](/reparacao-iphone/ecra/), linhas na imagem ou toque que falha.
- [Bateria](/reparacao-iphone/bateria/) que não chega ao fim do dia ou telemóvel que se desliga com carga.
- [Conector de carga](/reparacao-iphone/conector-carga/) com folga ou que só carrega numa posição.
- [Câmara](/reparacao-iphone/camera/) desfocada, com manchas ou a tremer.
- [Danos por líquidos](/reparacao-iphone/danos-agua/), mesmo que o iPhone ainda ligue.

## Descubra o modelo exato

Abra Definições, Geral e Informações. Aí encontra o nome do modelo e o número de série. Um iPhone 13 e um iPhone 13 Pro usam ecrãs diferentes, por isso este detalhe muda a peça e o preço.

## Peças e avisos do sistema

Nos modelos recentes, o iOS mostra o histórico de peças e assistência e pode avisar quando um ecrã ou uma bateria não são reconhecidos. Pergunte sempre que tipo de peça está no orçamento e se alguma função fica limitada.

## Antes de entregar o iPhone

Faça uma cópia no iCloud ou num computador e confirme que sabe o código e a palavra-passe da conta Apple. Não os escreva no formulário. O nosso guia de [cópia de segurança](/blog/copia-de-seguranca-antes-de-reparar/) explica cada passo.

## Ainda está na garantia?

Se o problema é um defeito e não um acidente, fale primeiro com quem lhe vendeu o iPhone. Veja os seus [direitos em Portugal](/blog/garantia-e-reparacao-direitos-em-portugal/).""",
 """## The most requested iPhone repairs

- [Cracked screen](/reparacao-iphone/ecra/), lines on the display or touch that fails.
- [Battery](/reparacao-iphone/bateria/) that does not last the day or a phone that switches off with charge left.
- [Charging port](/reparacao-iphone/conector-carga/) that is loose or only charges in one position.
- [Camera](/reparacao-iphone/camera/) that is blurred, stained or shaking.
- [Liquid damage](/reparacao-iphone/danos-agua/), even if the iPhone still turns on.

## Find the exact model

Open Settings, General and About. You will see the model name and serial number. An iPhone 13 and an iPhone 13 Pro use different screens, so this detail changes the part and the price.

## Parts and system notices

On recent models, iOS shows a parts and service history and may warn you when a screen or battery is not recognised. Always ask which type of part is in the quote and whether any feature will be limited.

## Before handing over your iPhone

Back it up to iCloud or a computer and make sure you know the passcode and Apple account password. Do not write them in the form. Our [backup guide](/blog/copia-de-seguranca-antes-de-reparar/) explains each step.

## Still under warranty?

If the problem is a defect rather than an accident, speak first to the shop that sold you the iPhone. See your [rights in Portugal](/blog/garantia-e-reparacao-direitos-em-portugal/)."""),
'reparacao-smartphone': _s(
 'Reparação de telemóveis Android em Portugal: peça orçamento', 'Android phone repair in Portugal: request a quote',
 'Samsung, Xiaomi, Huawei e outras marcas: ecrã, bateria, carga e software. Diga-nos o modelo e os sintomas e receba um orçamento antes de decidir.',
 'Samsung, Xiaomi, Huawei and other brands: screen, battery, charging and software. Tell us the model and symptoms and get a quote before deciding.',
 """## O que pode estar a falhar

- **Ecrã:** vidro partido, manchas pretas ou toque que não responde.
- **Bateria:** descarrega depressa, aquece ou faz o telemóvel reiniciar.
- **Carga:** a ficha não encaixa ou o telemóvel [não carrega](/blog/telemovel-nao-carrega/).
- **Som e microfone:** não o ouvem nas chamadas ou o som sai distorcido.
- **Software:** bloqueios, publicidade estranha ou sinais de [vírus](/blog/telemovel-com-virus-sinais/).

## Como saber o modelo

Nas definições, procure a secção sobre o telefone. O nome comercial não basta: há modelos com o mesmo nome e peças diferentes conforme o país. Copie também o código do modelo, que costuma ter letras e números.

## Quanto custa

O ecrã é, quase sempre, a reparação mais cara, porque muitos Android usam painéis OLED. Explicamos o que pesa no valor em [quanto custa reparar um ecrã](/blog/quanto-custa-reparar-ecra-telemovel/). Se o orçamento ficar perto do preço do equipamento, compare as opções em [reparar ou comprar novo](/blog/reparar-ou-comprar-telemovel-novo/).

## Enquanto espera

Guarde as fotografias e os contactos, sobretudo se o ecrã está partido. Se a tampa traseira se levantou, desligue o telemóvel e não o carregue: pode ser uma [bateria inchada](/blog/bateria-inchada-o-que-fazer/).""",
 """## What may be failing

- **Screen:** broken glass, black stains or touch that does not respond.
- **Battery:** drains quickly, gets hot or makes the phone restart.
- **Charging:** the plug does not fit or the phone [will not charge](/blog/telemovel-nao-carrega/).
- **Sound and microphone:** people cannot hear you on calls or the sound is distorted.
- **Software:** freezing, strange adverts or signs of a [virus](/blog/telemovel-com-virus-sinais/).

## How to find the model

Look for the about phone section in settings. The commercial name is not enough: some models share a name but use different parts depending on the country. Copy the model code too, which is usually a mix of letters and numbers.

## What it costs

The screen is almost always the most expensive repair, because many Android phones use OLED panels. We explain what drives the price in [how much a screen repair costs](/blog/quanto-custa-reparar-ecra-telemovel/). If the quote is close to the price of the device, compare your options in [repair or buy new](/blog/reparar-ou-comprar-telemovel-novo/).

## While you wait

Save your photos and contacts, especially if the screen is broken. If the back cover has lifted, switch the phone off and do not charge it: it may be a [swollen battery](/blog/bateria-inchada-o-que-fazer/)."""),
'reparacao-macbook': _s(
 'Reparação de MacBook Air e Pro em Portugal: peça orçamento', 'MacBook Air and Pro repair in Portugal: request a quote',
 'MacBook que não liga, bateria fraca, teclado ou ecrã com problemas? Peça uma avaliação para o seu modelo, Intel ou Apple silicon.',
 'MacBook not turning on, weak battery, keyboard or screen problems? Request an assessment for your model, Intel or Apple silicon.',
 """## Problemas que avaliamos num MacBook

- Não liga, ou liga e o ecrã fica preto. Comece pelo guia [o MacBook não liga](/blog/macbook-nao-liga/).
- A bateria pede assistência ou dura muito menos do que antes.
- Teclas presas, repetidas ou que não respondem.
- Linhas no ecrã ou imagem que desaparece quando mexe na tampa.
- Líquido entornado sobre o teclado.

## Identifique o seu modelo

Abra o menu Apple e escolha a opção sobre este Mac. Indique o nome, o ano e se tem processador Intel ou Apple silicon. Se não liga, o número do modelo está gravado na base, a começar por A.

## O que pode e o que não pode ser melhorado

Na maioria dos MacBook recentes, a memória e o armazenamento estão soldados à placa, por isso não se aumentam depois da compra. Em alguns modelos mais antigos com processador Intel, ainda é possível trocar o disco.

## Entornou líquido?

Desligue-o, retire o carregador e não o volte a ligar para experimentar. Vire-o aberto, em forma de tenda, para o líquido não descer para a placa, e peça uma avaliação depressa.

## Os seus ficheiros

Nos modelos com armazenamento soldado, recuperar dados depois de uma avaria na placa é mais difícil. Se o MacBook ainda liga, faça já uma cópia com a Time Machine.""",
 """## Problems we assess on a MacBook

- It will not turn on, or it starts with a black screen. Begin with our guide [MacBook will not turn on](/blog/macbook-nao-liga/).
- The battery asks for service or lasts much less than before.
- Keys that stick, repeat or do not respond.
- Lines on the screen or an image that disappears when you move the lid.
- Liquid spilled on the keyboard.

## Identify your model

Open the Apple menu and choose About This Mac. Give the name, the year and whether it has an Intel or Apple silicon processor. If it will not turn on, the model number is engraved on the base and starts with A.

## What can and cannot be upgraded

On most recent MacBooks, memory and storage are soldered to the board, so they cannot be increased after purchase. On some older Intel models the drive can still be replaced.

## Spilled liquid?

Switch it off, unplug the charger and do not turn it on again to test it. Stand it open like a tent so the liquid does not run down to the board, and request an assessment quickly.

## Your files

On models with soldered storage, recovering data after a board failure is harder. If the MacBook still turns on, back it up with Time Machine now."""),
'reparacao-portatil': _s(
 'Reparação de portáteis em Portugal: ecrã, bateria, calor', 'Laptop repair in Portugal: screen, battery, overheating',
 'Portátil lento, a aquecer, com o ecrã partido ou sem bateria? Indique a marca e o modelo e peça um orçamento antes de decidir.',
 'Slow laptop, overheating, broken screen or dead battery? Share the brand and model and request a quote before deciding.',
 """## Avarias frequentes em portáteis

- **Ecrã:** partido, com linhas ou muito escuro.
- **Bateria:** só funciona ligado à corrente ou desliga-se com carga.
- **Aquecimento:** ventoinha sempre no máximo ou portátil que se desliga sozinho.
- **Teclado e painel tátil:** teclas que falham ou cursor que salta.
- **Dobradiças:** tampa presa, com folga ou a partir o plástico.
- **Ficha de corrente:** só carrega se segurar no cabo.

## Lento ou avariado?

Muitos portáteis lentos não têm uma avaria: falta-lhes um disco SSD, memória ou uma limpeza. Faça o teste do nosso guia [computador lento](/blog/computador-lento-o-que-fazer/) e diga-nos o resultado.

## Se aquece, trate disso cedo

O calor desgasta a bateria e reduz a velocidade. Veja as causas e o que pode resolver em casa em [portátil a aquecer](/blog/portatil-a-aquecer/). Se a base estiver deformada, desligue-o e não o carregue.

## Onde está a referência

Vire o portátil e procure a etiqueta na base. Precisamos da marca e do código completo, não só da gama. O mesmo nome comercial pode ter ecrãs e baterias diferentes.

## Antes de entregar

Copie os documentos para um disco externo e termine a sessão no navegador e no email. Se o portátil é da empresa, confirme primeiro com quem gere os equipamentos.""",
 """## Common laptop faults

- **Screen:** broken, with lines or very dark.
- **Battery:** only works when plugged in or switches off with charge left.
- **Overheating:** fan always at full speed or a laptop that shuts down by itself.
- **Keyboard and trackpad:** keys that fail or a cursor that jumps.
- **Hinges:** lid that is stuck, loose or cracking the plastic.
- **Power socket:** only charges if you hold the cable.

## Slow or broken?

Many slow laptops are not faulty: they need an SSD, more memory or a clean. Do the test in our [slow computer](/blog/computador-lento-o-que-fazer/) guide and tell us the result.

## If it gets hot, deal with it early

Heat wears the battery and reduces speed. See the causes and what you can fix at home in [laptop overheating](/blog/portatil-a-aquecer/). If the base is deformed, switch it off and do not charge it.

## Where to find the reference

Turn the laptop over and look for the label on the base. We need the brand and the full code, not just the range. The same commercial name can have different screens and batteries.

## Before handing it over

Copy your documents to an external drive and sign out of your browser and email. If the laptop belongs to your employer, check first with whoever manages the equipment."""),
'reparacao-tablet': _s(
 'Reparação de tablets e iPad em Portugal: peça orçamento', 'Tablet and iPad repair in Portugal: request a quote',
 'Ecrã partido, tablet que não liga ou não carrega? Reparação de iPad e tablets Android com orçamento antes de avançar.',
 'Broken screen, tablet not turning on or not charging? iPad and Android tablet repair with a quote before any work starts.',
 """## Vidro partido ou ecrã partido?

Em alguns tablets, o vidro e a imagem são peças separadas. Se a imagem está perfeita e só o vidro estalou, pode bastar trocar o vidro. Noutros, estão colados e substituem-se em conjunto. Diga-nos se vê bem a imagem e se o toque responde em toda a superfície.

## Outros problemas comuns

- O tablet [não liga](/blog/tablet-nao-liga/) ou fica parado no logótipo.
- Carrega muito devagar ou a ficha abana.
- A bateria acaba depressa ou a tampa está a levantar.
- Está lento, sem espaço ou já não instala aplicações.

## Que informação ajuda

Procure o modelo na parte de trás ou nas definições. No iPad, começa pela letra A. Indique também se tem capa com teclado ou caneta, porque alguns conectores só servem para esses acessórios.

## Compensa reparar?

Veja primeiro se o tablet ainda recebe atualizações. Se sim, uma bateria ou um conector costumam compensar. Num modelo muito antigo, o ecrã pode custar mais do que vale a pena. Dizemos-lhe isso com franqueza.

## Tablets de crianças

Retire a capa, limpe a porta de carga com cuidado e verifique se há peças soltas de vidro. Se a criança precisa do tablet para a escola, diga-o no pedido para podermos falar de prazos.""",
 """## Broken glass or broken display?

On some tablets the glass and the display are separate parts. If the image is perfect and only the glass has cracked, replacing the glass may be enough. On others they are bonded and replaced together. Tell us whether the image is clear and whether touch responds across the whole surface.

## Other common problems

- The tablet [will not turn on](/blog/tablet-nao-liga/) or is stuck on the logo.
- It charges very slowly or the plug wobbles.
- The battery runs out quickly or the cover is lifting.
- It is slow, out of space or no longer installs apps.

## What information helps

Look for the model on the back or in settings. On an iPad it starts with the letter A. Also say whether you use a keyboard case or pen, because some connectors only serve those accessories.

## Is it worth repairing?

First check whether the tablet still receives updates. If it does, a battery or charging port is usually worth it. On a very old model the screen may cost more than it is worth. We will tell you frankly.

## Children's tablets

Remove the case, clean the charging port carefully and check for loose pieces of glass. If the child needs the tablet for school, say so in your request so that we can discuss timing."""),
'reparacao-computador': _s(
 'Reparação de computadores em Portugal: PC lento ou avariado', 'Computer repair in Portugal: slow or faulty PC',
 'Computador que não liga, lento, com erros ou com vírus? Descreva os sintomas e peça uma avaliação e orçamento antes de decidir.',
 'Computer not starting, slow, showing errors or infected? Describe the symptoms and request an assessment and quote before deciding.',
 """## O que nos pode trazer

- Computador que não liga ou que se desliga sozinho.
- Ecrã azul, erros ao arrancar ou reinícios sem aviso.
- Lentidão no dia a dia.
- Ruídos na ventoinha ou no disco.
- Publicidade, programas estranhos ou suspeita de [vírus](/remocao-de-virus/).

## Não liga? Verifique isto

Teste outra tomada e outro cabo de alimentação. Veja se o interruptor da fonte, na traseira, está ligado. Se as ventoinhas rodam e não há imagem, experimente outro cabo ou outro monitor. Estas respostas ajudam a distinguir uma fonte avariada de um problema na placa gráfica ou na memória.

## Melhorar em vez de substituir

Um computador de secretária é mais fácil de melhorar do que um portátil. Um disco SSD e mais memória mudam muito a experiência num equipamento com alguns anos. Comece por perceber [o que o está a atrasar](/blog/computador-lento-o-que-fazer/).

## O disco faz barulho?

Estalidos repetidos são um aviso sério. Desligue o computador e não insista. Os ficheiros vêm primeiro: veja a nossa página de [recuperação de dados](/recuperacao-de-dados/).

## O que indicar no pedido

Marca e modelo ou, se foi montado à medida, as peças que conhece. Diga a versão do Windows, quando o problema começou e o que mudou antes: uma atualização, um programa novo ou uma falha de energia.""",
 """## What you can bring us

- A computer that will not start or switches itself off.
- Blue screen, startup errors or restarts without warning.
- Slowness in everyday use.
- Noise from the fan or drive.
- Adverts, strange programs or a suspected [virus](/remocao-de-virus/).

## Will not turn on? Check this

Try another socket and another power cable. See whether the switch on the power supply, at the back, is on. If the fans spin but there is no image, try another cable or monitor. These answers help tell a faulty power supply from a graphics card or memory problem.

## Upgrade instead of replacing

A desktop is easier to upgrade than a laptop. An SSD and more memory make a big difference on a computer that is a few years old. Start by finding out [what is slowing it down](/blog/computador-lento-o-que-fazer/).

## Is the drive making noise?

Repeated clicking is a serious warning. Switch the computer off and do not insist. Files come first: see our [data recovery](/recuperacao-de-dados/) page.

## What to include in your request

Brand and model or, if it was custom built, the parts you know. Give the Windows version, when the problem started and what changed beforehand: an update, a new program or a power cut."""),
'reparacao-outros': _s(
 'Reparação de outros equipamentos eletrónicos: peça avaliação', 'Repair of other electronic devices: request an assessment',
 'Consolas, relógios inteligentes, auriculares e outros equipamentos. Diga-nos o que tem e o que falha e confirmamos se é possível reparar.',
 'Consoles, smartwatches, earphones and other devices. Tell us what you have and what is wrong and we will confirm whether it can be repaired.',
 """## Não encontrou o seu equipamento?

Esta página é para tudo o que não cabe nas outras: consolas, comandos, relógios inteligentes, auriculares, leitores de livros digitais, colunas ou monitores. Nem tudo tem reparação viável, por isso confirmamos primeiro se podemos ajudar.

## O que precisamos de saber

- Que equipamento é, a marca e o modelo.
- O que deixou de funcionar e desde quando.
- Se caiu, se apanhou água ou se já foi aberto.
- Quanto custaria substituí-lo, se souber.

## Porque alguns equipamentos não compensam

Os auriculares sem fios e alguns relógios são colados durante o fabrico. Abri-los pode destruir a caixa e as peças são difíceis de encontrar. Nesses casos, dizemos-lhe logo que é melhor não gastar dinheiro.

## Já sabe que não tem arranjo?

Não o deite no lixo comum, sobretudo se tiver bateria. Veja onde [entregar equipamentos usados](/blog/telemovel-antigo-vender-doar-reciclar/) em Portugal.""",
 """## Did not find your device?

This page is for everything that does not fit the others: consoles, controllers, smartwatches, earphones, e-readers, speakers or monitors. Not everything can be repaired sensibly, so we first confirm whether we can help.

## What we need to know

- What the device is, with brand and model.
- What stopped working and since when.
- Whether it was dropped, got wet or has been opened before.
- What it would cost to replace, if you know.

## Why some devices are not worth it

Wireless earphones and some watches are glued together during manufacture. Opening them can destroy the casing and parts are hard to find. In those cases we tell you straight away that it is better not to spend the money.

## Already know it cannot be fixed?

Do not put it in general waste, especially if it has a battery. See where to [take used devices](/blog/telemovel-antigo-vender-doar-reciclar/) in Portugal."""),
'reparacao-iphone/ecra': _s(
 'Trocar ecrã de iPhone em Portugal: preço e opções de peça', 'iPhone screen replacement in Portugal: price and part options',
 'Vidro partido, linhas ou toque que falha no iPhone? Saiba que peças existem, o que muda no preço e peça um orçamento para o seu modelo.',
 'Broken glass, lines or failing touch on your iPhone? Learn which parts exist, what changes the price and request a quote for your model.',
 """## Sinais de que o ecrã precisa de ser trocado

- Vidro partido, mesmo que a imagem esteja boa.
- Linhas verdes, roxas ou pretas.
- Zonas que não respondem ao toque ou toques que acontecem sozinhos.
- Imagem muito escura ou ecrã preto com som.

## O que muda o preço

O modelo é o fator principal. Os iPhone com ecrã OLED têm peças mais caras do que os modelos com LCD. Depois vem a origem da peça: original, compatível ou recondicionada. Leia [quanto custa reparar um ecrã](/blog/quanto-custa-reparar-ecra-telemovel/) para saber o que perguntar.

## True Tone e avisos

Nos modelos recentes, o ecrã está associado ao telemóvel. Depois da troca, o iOS pode mostrar um aviso sobre a peça, e o True Tone pode precisar de configuração. Pergunte como ficam estas funções no seu caso.

## Enquanto o ecrã ainda responde

Faça uma cópia de segurança agora. Se o toque falhar por completo, deixa de conseguir introduzir o código, e até ligar o iPhone a um computador se torna mais difícil.""",
 """## Signs that the screen needs replacing

- Broken glass, even if the image is fine.
- Green, purple or black lines.
- Areas that do not respond to touch, or touches that happen by themselves.
- A very dark image or a black screen with sound.

## What changes the price

The model is the main factor. iPhones with an OLED screen have more expensive parts than LCD models. Then comes the origin of the part: original, compatible or refurbished. Read [how much a screen repair costs](/blog/quanto-custa-reparar-ecra-telemovel/) to know what to ask.

## True Tone and notices

On recent models the screen is paired with the phone. After replacement, iOS may show a notice about the part, and True Tone may need to be set up. Ask how these features will behave in your case.

## While the screen still responds

Make a backup now. If touch fails completely you will not be able to enter the passcode, and even connecting the iPhone to a computer becomes harder."""),
'reparacao-iphone/bateria': _s(
 'Trocar bateria de iPhone em Portugal: sinais e orçamento', 'iPhone battery replacement in Portugal: signs and quote',
 'O iPhone desliga-se com carga ou não chega ao fim do dia? Veja os sinais de uma bateria gasta e peça um orçamento para o seu modelo.',
 'iPhone switching off with charge left or not lasting the day? See the signs of a worn battery and request a quote for your model.',
 """## Como ver o estado da bateria

Abra Definições e Bateria e procure a informação sobre a saúde. A capacidade máxima compara a bateria com o estado em que estava quando era nova. Abaixo de 80%, é natural notar menos autonomia. O nosso artigo [quando substituir a bateria](/blog/quando-substituir-bateria-iphone/) ajuda a interpretar o valor.

## Sinais de desgaste

- Desliga-se com 20% ou 30% de carga.
- Fica lento quando a bateria está baixa.
- Aquece em tarefas simples ou durante a carga.
- O sistema recomenda assistência.

## Pare se o ecrã estiver a levantar

É um sinal de bateria inchada. Desligue o iPhone, não o carregue e não empurre o ecrã para dentro. Siga as instruções para uma [bateria inchada](/blog/bateria-inchada-o-que-fazer/).

## Compensa trocar?

Num iPhone que ainda recebe atualizações, a bateria é das reparações com melhor relação entre custo e benefício. Se também tiver o ecrã partido, peça os dois valores juntos: o telemóvel só é aberto uma vez.""",
 """## How to check battery condition

Open Settings and Battery and look for the health information. Maximum capacity compares the battery with when it was new. Below 80% it is natural to notice shorter battery life. Our article on [when to replace the battery](/blog/quando-substituir-bateria-iphone/) helps you read the figure.

## Signs of wear

- It switches off with 20% or 30% left.
- It slows down when the battery is low.
- It gets hot during simple tasks or while charging.
- The system recommends service.

## Stop if the screen is lifting

It is a sign of a swollen battery. Switch the iPhone off, do not charge it and do not push the screen back in. Follow the steps for a [swollen battery](/blog/bateria-inchada-o-que-fazer/).

## Is it worth replacing?

On an iPhone that still receives updates, the battery is one of the best-value repairs. If the screen is also broken, ask for both prices together: the phone is only opened once."""),
'reparacao-iphone/camera': _s(
 'Reparar câmara de iPhone: desfocada, preta ou a tremer', 'iPhone camera repair: blurred, black or shaking',
 'Fotografias desfocadas, imagem preta ou câmara a tremer no iPhone? Veja o que testar primeiro e peça um orçamento de reparação.',
 'Blurred photos, black image or shaking camera on your iPhone? See what to test first and request a repair quote.',
 """## Teste antes de reparar

- Retire a capa e a película da lente e limpe o vidro com um pano macio.
- Feche a aplicação, reinicie o iPhone e experimente outra vez.
- Veja se o problema surge em todas as lentes ou só numa.
- Teste a câmara noutra aplicação, como uma videochamada.

## Vidro ou câmara?

Se a fotografia tem um halo, pontos ou riscos sempre no mesmo sítio, o vidro exterior pode estar partido ou sujo por dentro. Se a imagem treme, não foca ou fica preta, o problema está mais provavelmente no módulo. São reparações diferentes, com preços diferentes.

## Porque é que a câmara treme

Muitos iPhone têm estabilização ótica: a lente move-se para compensar as mãos. Uma queda ou a vibração prolongada, como a de um suporte de mota, pode danificar esse mecanismo.

## Câmara frontal e Face ID

Nos modelos com Face ID, a zona frontal tem vários sensores associados ao telemóvel. Diga-nos se o reconhecimento facial também deixou de funcionar, porque isso altera a avaliação.""",
 """## Test before repairing

- Remove the case and any lens protector and clean the glass with a soft cloth.
- Close the app, restart the iPhone and try again.
- See whether the problem affects every lens or only one.
- Test the camera in another app, such as a video call.

## Glass or camera?

If photos have a halo, dots or scratches always in the same place, the outer glass may be broken or dirty inside. If the image shakes, does not focus or is black, the problem is more likely in the module. These are different repairs with different prices.

## Why the camera shakes

Many iPhones have optical stabilisation: the lens moves to compensate for your hands. A drop or prolonged vibration, such as from a motorbike mount, can damage that mechanism.

## Front camera and Face ID

On models with Face ID, the front area has several sensors paired with the phone. Tell us whether face recognition has also stopped working, because that changes the assessment."""),
'reparacao-iphone/conector-carga': _s(
 'iPhone não carrega? Reparar conector de carga em Portugal', 'iPhone not charging? Charging port repair in Portugal',
 'O cabo abana ou o iPhone só carrega numa posição? Faça os testes certos e peça um orçamento para reparar o conector de carga.',
 'Cable loose or iPhone only charging in one position? Run the right tests and request a quote to repair the charging port.',
 """## É mesmo o conector?

Em muitos casos, não é. Antes de pedir a reparação, teste outro cabo e outro carregador e olhe para dentro da porta com uma luz. O cotão dos bolsos acumula-se no fundo e impede a ficha de entrar até ao fim. O guia [telemóvel não carrega](/blog/telemovel-nao-carrega/) explica como limpar sem riscos.

## Sinais de conector danificado

- A ficha entra até ao fim, mas abana.
- Só carrega numa posição ou se segurar no cabo.
- Carrega sem fios, mas não por cabo.
- O computador não reconhece o iPhone.
- Surge um aviso de líquido, mesmo com a porta seca.

## Lightning ou USB-C

Os iPhone 15 e posteriores usam USB-C. Os anteriores, com algumas exceções, usam Lightning. A peça é diferente e costuma incluir também o microfone, por isso diga-nos se as chamadas têm falhas de som.

## Aviso de líquido

Se o iPhone avisar que há líquido no conector, retire o cabo e deixe-o secar num local arejado, com a porta virada para baixo. Não use secador nem cotonetes. Se o aviso continuar no dia seguinte, peça uma avaliação.""",
 """## Is it really the port?

In many cases it is not. Before requesting a repair, test another cable and another charger and look inside the port with a light. Pocket lint builds up at the bottom and stops the plug from going all the way in. Our guide to a [phone that will not charge](/blog/telemovel-nao-carrega/) explains how to clean it safely.

## Signs of a damaged port

- The plug goes all the way in but wobbles.
- It only charges in one position or if you hold the cable.
- It charges wirelessly but not by cable.
- The computer does not recognise the iPhone.
- A liquid warning appears even when the port is dry.

## Lightning or USB-C

The iPhone 15 and later use USB-C. Earlier models, with some exceptions, use Lightning. The part is different and usually includes the microphone too, so tell us if calls have sound problems.

## Liquid warning

If the iPhone warns of liquid in the port, unplug the cable and let it dry somewhere ventilated with the port facing down. Do not use a hairdryer or cotton buds. If the warning is still there the next day, request an assessment."""),
'reparacao-iphone/danos-agua': _s(
 'iPhone molhado? Reparar danos por água em Portugal', 'iPhone got wet? Liquid damage repair in Portugal',
 'O iPhone caiu à água? Desligue-o, não o carregue e esqueça o arroz. Saiba o que fazer nas primeiras horas e peça uma avaliação.',
 'iPhone dropped in water? Switch it off, do not charge it and forget the rice. Learn what to do in the first hours and request an assessment.',
 """## Nas primeiras horas

- Desligue o iPhone, se ainda estiver ligado.
- Não ligue o carregador, nem para ver se funciona.
- Retire a capa e o cartão SIM e seque o exterior com um pano.
- Deixe-o num local arejado. Não use arroz, secador ou forno.

O nosso guia [o telemóvel caiu na água](/blog/telemovel-caiu-na-agua/) explica o motivo de cada passo.

## Resistente à água não é à prova de água

Os iPhone recentes resistem a salpicos e a mergulhos curtos em água doce, mas essa proteção diminui com o tempo, com as quedas e com reparações anteriores. Água salgada, cloro e bebidas com açúcar são mais agressivos.

## Porque é urgente

O estrago não vem só do curto-circuito. A corrosão continua nos dias seguintes, mesmo que o iPhone tenha voltado a funcionar. Uma limpeza interna feita cedo tem mais hipóteses de resultar.

## O que se pode esperar

Não é possível prometer a recuperação antes de abrir e avaliar. Se os dados são o mais importante, diga-o logo: muda a ordem do trabalho. Veja também a [recuperação de dados](/recuperacao-de-dados/).""",
 """## In the first few hours

- Switch off the iPhone if it is still on.
- Do not connect the charger, not even to see whether it works.
- Remove the case and SIM card and dry the outside with a cloth.
- Leave it somewhere ventilated. Do not use rice, a hairdryer or an oven.

Our guide [dropped your phone in water](/blog/telemovel-caiu-na-agua/) explains the reason for each step.

## Water resistant is not waterproof

Recent iPhones resist splashes and short dips in fresh water, but that protection decreases with time, drops and previous repairs. Salt water, chlorine and sugary drinks are more aggressive.

## Why it is urgent

The damage does not come only from the short circuit. Corrosion continues over the following days, even if the iPhone has started working again. An internal clean done early has a better chance of success.

## What to expect

Recovery cannot be promised before opening and assessing the phone. If your data matters most, say so from the start: it changes the order of the work. See also [data recovery](/recuperacao-de-dados/)."""),
'transferencia-de-dados': _s(
 'Transferência de dados entre telemóveis e computadores', 'Data transfer between phones and computers',
 'Passe contactos, fotografias, mensagens e documentos para o equipamento novo. Ajuda com Android, iPhone, Windows e Mac em Portugal.',
 'Move contacts, photos, messages and documents to your new device. Help with Android, iPhone, Windows and Mac in Portugal.'),
'remocao-de-virus': _s(
 'Remoção de vírus em computadores e telemóveis em Portugal', 'Virus removal for computers and phones in Portugal',
 'Publicidade, lentidão ou programas estranhos? Removemos vírus e software malicioso e revemos a segurança do equipamento. Peça orçamento.',
 'Adverts, slowness or strange programs? We remove viruses and malicious software and review your device security. Request a quote.'),
'recuperacao-de-dados': _s(
 'Recuperação de dados em Portugal: discos e telemóveis', 'Data recovery in Portugal: drives and phones',
 'Ficheiros apagados, disco que não abre ou telemóvel que não liga? Pare de usar o equipamento e peça uma avaliação de recuperação.',
 'Deleted files, a drive that will not open or a phone that will not turn on? Stop using the device and request a recovery assessment.'),
}

BLOG_SEO = {
'blog/quando-substituir-bateria-iphone': _s(
 'Quando substituir a bateria do iPhone? Sinais a ter em conta', 'When to replace your iPhone battery: signs to look for',
 'Saúde da bateria, autonomia e desligamentos inesperados: aprenda a ler os sinais e saiba quando vale a pena trocar a bateria do iPhone.',
 'Battery health, battery life and unexpected shutdowns: learn to read the signs and when it is worth replacing your iPhone battery.'),
'blog/telemovel-caiu-na-agua': _s(
 'Telemóvel caiu na água: o que fazer nos primeiros minutos', 'Phone dropped in water: what to do in the first minutes',
 'Desligue, não carregue e esqueça o arroz. Veja passo a passo o que fazer, e o que evitar, quando o telemóvel cai na água.',
 'Switch off, do not charge and forget the rice. See step by step what to do, and what to avoid, when your phone falls in water.'),
'blog/macbook-nao-liga': _s(
 'MacBook não liga? O que verificar antes de pedir ajuda', 'MacBook will not turn on? What to check before asking for help',
 'Carregador, ecrã preto ou placa? Faça estas verificações simples quando o MacBook não liga e saiba quando deve parar.',
 'Charger, black screen or board? Run these simple checks when your MacBook will not turn on and learn when to stop.'),
}
