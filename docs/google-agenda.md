# Ligar o Simão ao Google Agenda

A agenda do Simão funciona sozinha. Esta ligação é opcional e começa desligada. Ela usa um "ID de cliente" que você mesmo cria, de graça, na sua conta Google. O Simão nunca pede a sua senha.

Os nomes dos menus são os da documentação do Google consultada em dezembro de 2026 (podem aparecer em inglês).

## 1. Criar o projeto
1. Abra https://console.cloud.google.com e crie um projeto (por exemplo, "Simao").
2. Em **APIs e serviços > Biblioteca**, procure **Google Calendar API** e clique em **Ativar**.

## 2. Configurar a tela de permissão
1. Abra **Google Auth Platform** e preencha o nome do app e o seu e-mail.
2. Em público (**Audience**), escolha **Externo**.
3. Ainda em **Audience**, adicione o seu e-mail como **usuário de teste**.

## 3. Criar o ID de cliente
1. Em **Google Auth Platform > Clients**, clique em **Create Client**.
2. Em tipo de aplicativo, escolha **Desktop app** (app para computador).
3. Copie o **ID do cliente** e o **segredo do cliente** na hora: o segredo só é mostrado inteiro uma vez.

## 4. Conectar no Simão
1. Em **Configurações**, clique em **Google Agenda: conectar ou desconectar**.
2. Cole o ID e o segredo e clique em **Conectar Google Agenda**.
3. No navegador, entre na sua conta. Se aparecer o aviso de app não verificado, é o seu próprio app: siga em frente.
4. Marque a permissão de ver e editar eventos, se houver caixa para marcar, e volte para o Simão.

## Atenção: no modo "Teste" a ligação vence em 7 dias
Enquanto o app estiver como **Testing**, o Google faz a autorização vencer 7 dias depois. O Simão avisa; é só desconectar e conectar de novo.

Para não vencer toda semana: em **Audience**, clique em **Publish app** (passar para "In production"). Para uso pessoal não é preciso pedir a verificação; o aviso de "app não verificado" continua aparecendo ao conectar.

O Google também apaga IDs de cliente parados por 6 meses (avisa por e-mail antes).

## O que o Simão faz com a sua agenda
- Usa só a agenda **principal**, com a permissão `calendar.events.owned` (ver e editar eventos das agendas que são suas).
- Traz os eventos de hoje até 90 dias à frente, a cada 5 minutos e quando você pergunta. Os que se repetem aparecem data por data; o Simão não cria repetição.
- O que você marca no Simão é criado no Google, com 30 minutos de duração. Os compromissos que já estavam no Simão são enviados quando você conecta.
- Desmarcar apaga nos dois. Se o evento não foi criado pelo Simão, ele pergunta antes. Em evento repetido, apaga só aquela data.
- Lembra eventos com horário na hora em que começam, e os de dia inteiro às 9h. Os avisos configurados no próprio Google continuam como estão.

## Desligar
**Desconectar** pede ao Google para cancelar a autorização e apaga o que estava guardado no computador. Os eventos que vieram do Google saem da lista do Simão; os que estão no Google continuam lá. Se não houver internet na hora, remova o acesso em https://myaccount.google.com/permissions.
