# Mamute

## Entrevista por voz em português do Brasil

Em `/generate-program`, entre com sua conta do Clerk, selecione **Iniciar chamada** e autorize o microfone. Espere o Mamute terminar a pergunta antes de responder.

O Mamute pergunta se você quer começar e coleta idade, peso, altura, lesões ou limitações, objetivo, dias disponíveis por semana, experiência e restrições alimentares. Você pode responder a várias perguntas de uma vez. Na revisão, diga, por exemplo, “Na verdade, posso treinar três dias”. Depois de ouvir o resumo corrigido, diga “Sim, pode salvar”.

A página `/profile` mostra o programa ativo mais recente da sua conta. Ele inclui um treino semanal e ideias de refeições para um dia, sem prescrever uma meta de calorias. Encerrar antes da confirmação descarta a entrevista.

## Configuração

1. Use os arquivos `backend/.env_sample` e `frontend/.env_sample` como referência. Mantenha os segredos de cada serviço no respectivo `.env`. Configure o PostgreSQL e as chaves do Clerk.
2. Em `backend/.env`, preencha `CLERK_ISSUER` com a URL HTTPS da Frontend API do seu aplicativo Clerk, sem acrescentar o caminho do JWKS. O webhook `user.created` em `/webhooks/clerk` precisa ter criado o perfil local da conta. Se ele estiver ausente, confira a entrega e reenvie esse evento pelo painel do Clerk.
3. Preencha `OPENAI_API_KEY` **somente em `backend/.env`** com uma [chave da API da OpenAI](https://platform.openai.com/api-keys) com acesso a transcrição, Responses e Realtime. As chamadas usam a sua conta da API.
4. Com o Docker em execução, rode na raiz do repositório.

```sh
docker compose --env-file backend/.env -f compose.dev.yaml up --build
```

Abra [Gerar programa](http://localhost:5173/generate-program). O serviço de voz verifica a configuração e a sessão antes de pedir acesso ao microfone. Após alterar o arquivo de ambiente, recrie o serviço do backend.

### Execução sem Docker

Com o PostgreSQL disponível, abra um terminal na pasta `backend` e use Python 3.13 com uv.

```sh
uv sync --locked
uv run python manage.py migrate
uv run uvicorn backend.asgi:application --host 127.0.0.1 --port 8000 --ws-max-size 32768
```

Em outro terminal, na pasta `frontend`, execute `npm ci` e `npm run dev -- --port 5173 --strictPort`. O Uvicorn serve as rotas do Django e o WebSocket do Pipecat. O comando padrão `manage.py runserver` não abre o WebSocket.

## Funcionamento e privacidade

- O Vite encaminha `/api/voice/` ao backend. O navegador consulta `GET /api/voice/status`, conecta a `/api/voice/call` por WebSocket e carrega o plano em `GET /api/voice/plan`. O backend [valida a sessão do Clerk](https://clerk.com/docs/guides/sessions/manual-jwt-verification) e determina o proprietário pelo identificador autenticado.
- O [Pipecat](https://docs.pipecat.ai/pipecat/learn/pipeline) recebe áudio mono a 16 kHz. O Silero detecta os intervalos de fala. A OpenAI transcreve os trechos de voz com `gpt-transcribe`, interpreta as respostas e cria o plano com `VOICE_MODEL` (padrão `gpt-5.4-mini`). A voz sintética usa OpenAI Realtime e retorna a 24 kHz.
- A OpenAI recebe os trechos de voz, os textos das perguntas e as respostas necessárias ao fluxo. O Mamute mantém o estado da entrevista em memória e a transcrição na página. O banco armazena o plano confirmado. Evite habilitar logs de depuração do Pipecat com dados pessoais.
- Cada processo admite uma chamada por perfil, com limite de 15 minutos e encerramento após 2 minutos de inatividade. Se usar várias réplicas, coordene esse limite entre elas e configure limites de consumo no provedor.
- Fora de localhost, use [HTTPS para acesso ao microfone](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia#privacy_and_security) e WSS. Defina `VOICE_ORIGINS` com as origens exatas do frontend, separadas por vírgulas, sem barra final. O proxy deve encaminhar o cookie de sessão, preservar `Origin` e permitir a atualização para WebSocket em `/api/voice/call`. Um build estático não inclui o proxy do servidor de desenvolvimento do Vite.

## Testes

Na pasta `backend`, rode `uv run python manage.py test` com um usuário do PostgreSQL que possa criar o banco de testes. O teste de integração usa o WebSocket ASGI, áudio sintético e persistência real no banco de teste. As respostas da OpenAI são simuladas e nenhuma chave paga é necessária para os testes.

Na pasta `frontend`, rode `npm run check` e `npm run build`. Para conferir o áudio real, faça uma chamada com o microfone, teste o botão de silenciar, corrija um dado na revisão e confirme que o treino aparece no perfil com a frequência escolhida.
