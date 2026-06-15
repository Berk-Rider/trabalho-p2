# BerkRider Anime Sessions API

API REST para organizar sessoes de anime em um cineclube: cadastro de animes, salas, fas, agendamento de sessoes, reservas, fila de espera, transicoes de estado e auditoria.

O dominio nao e CRUD puro: reservas dependem do estado da sessao, da capacidade da sala, da idade do fa, de conflitos de horario e da terminalidade do ciclo de vida.

## Como rodar

```bash
docker compose up --build
```

A API sobe em `http://localhost:8000`.

Locais importantes:

- Swagger/OpenAPI: `http://localhost:8000/docs`
- Atalho para Adminer pela API: `http://localhost:8000/adminer`
- Health check: `http://localhost:8000/health`
- Adminer: `http://localhost:8080`

Use autenticacao Basic Auth nos endpoints da API:

- usuario: `BerkRider`
- senha: `api123`

No Adminer, use:

- Sistema: `PostgreSQL`
- Servidor: `db`
- Usuario: `berkrider`
- Senha: `api123`
- Banco: `berkrider_anime`

Para rodar os testes:

```bash
docker compose run api pytest
```

Para testar rollback de migration em ambiente Docker:

```bash
docker compose run api alembic downgrade -1
docker compose run api alembic upgrade head
```

## Endpoints principais

- `POST /catalog/animes`: cadastra anime.
- `GET /catalog/animes`: lista animes.
- `POST /catalog/rooms`: cadastra sala.
- `DELETE /catalog/rooms/{room_id}`: remove sala somente se nao houver sessoes ativas.
- `POST /fans`: cadastra fa.
- `POST /screenings`: cria sessao em rascunho.
- `GET /screenings?status=scheduled&limit=20&offset=0`: lista sessoes com filtro e paginacao.
- `POST /screenings/{id}/schedule`: transicao `draft -> scheduled`.
- `POST /screenings/{id}/open-checkin`: transicao `scheduled -> check_in_open`.
- `POST /screenings/{id}/finish`: transicao `check_in_open -> finished`.
- `POST /screenings/{id}/cancel`: cancela sessao e reservas ativas.
- `POST /reservations`: cria reserva confirmada ou fila de espera.
- `GET /reservations?screening_id=1&status=confirmed`: lista reservas filtradas.

Exemplo de uso rapido no Swagger:

1. Abra `http://localhost:8000/docs`.
2. Clique em `Authorize`.
3. Informe `BerkRider` e `api123`.
4. Cadastre anime, sala e fa.
5. Crie uma sessao, agende a sessao e faca reservas ate lotar a sala.
6. Para conferir as tabelas no banco, abra `http://localhost:8000/adminer` ou direto `http://localhost:8080`.

## Modelo

```text
Anime 1---N Screening N---1 Room
                 |
                 N
             Reservation N---1 Fan
                 |
          ScreeningAudit N---1 Screening
```

Entidades principais:

- `Anime`: obra exibida, com estudio, classificacao indicativa, duracao e flag de atividade.
- `Room`: sala fisica com capacidade limitada e disponibilidade operacional.
- `Fan`: participante com idade, email, nickname e estado ativo/inativo.
- `Screening`: sessao de exibicao, com janela de horario, estado, lugares reservados e versao.
- `Reservation`: reserva de lugar, confirmada ou em fila de espera.
- `ScreeningAudit`: historico das transicoes de estado da sessao.

## Estados

Sessao:

```text
draft -> scheduled -> check_in_open -> finished
   |          |              |
   v          v              v
cancelled  cancelled      cancelled
```

Estados terminais: `finished` e `cancelled`. Depois deles a sessao ja produziu consequencias finais: exibicao encerrada ou cancelamento comunicado com reservas canceladas. Reabrir criaria historico contraditorio e poderia vender lugares em um evento que nao existe mais.

Reserva:

```text
confirmed -> checked_in
waitlisted -> cancelled
confirmed -> cancelled
confirmed -> no_show
```

## Regras de negocio implementadas

RN-001: uma sala nao pode ter duas sessoes ativas com horarios sobrepostos. Violacao: `SCREENING_TIME_CONFLICT`, HTTP 409.

RN-002: apenas sessoes `scheduled` ou `check_in_open` aceitam reservas. Violacao: `SCREENING_NOT_BOOKABLE`, HTTP 409.

RN-003: fa abaixo da classificacao indicativa do anime nao pode reservar. Violacao: `AGE_RATING_BLOCKED`, HTTP 409.

RN-004: se a capacidade chegar a zero, reservas individuais entram em fila quando `accept_waitlist=true`; grupos ou reservas sem fila recebem `SCREENING_FULL`, HTTP 409.

RN-005: um fa nao pode manter duas reservas ativas na mesma sessao. Violacao: `DUPLICATE_RESERVATION`, HTTP 409.

RN-006: sala com sessoes ativas nao pode ser deletada. Violacao: `ROOM_HAS_ACTIVE_SCREENINGS`, HTTP 409.

RN-007: transicoes fora da maquina de estados sao bloqueadas. Violacao: `INVALID_SCREENING_TRANSITION`, HTTP 409.

O calculo derivado aparece no resumo da sessao: `occupancy_rate = seats_reserved / room.capacity` e `seats_available = capacity - seats_reserved`.

## Requisitos tecnicos cobertos

- Dockerfile presente.
- `docker-compose.yml` com `api`, `db` PostgreSQL e `adminer`.
- `.env.example` com `DATABASE_URL`, `SECRET_KEY`, `PORT`, `API_USERNAME` e `API_PASSWORD`.
- SQLAlchemy como ORM.
- Alembic configurado.
- Tres migrations incrementais:
  - `0001_initial_anime_sessions.py`: tabelas principais.
  - `0002_waitlist_positions.py`: coluna/constraint de fila de espera.
  - `0003_screening_audits.py`: tabela de auditoria.
- Pydantic v2 em schemas de entrada e saida.
- Validators customizados em `AnimeCreate`, `FanCreate`, `RoomCreate`, `ReservationCreate` e `ScreeningWindowIn`.
- Erros padronizados por `BusinessError` e handler global.
- Endpoint com paginacao: `GET /screenings`.
- Endpoint com filtros opcionais: `GET /screenings` e `GET /reservations`.
- Operacoes de transicao de estado: `/schedule`, `/open-checkin`, `/finish`, `/cancel`.
- Camadas separadas: routers, services, repositories, schemas, models e core.
- Testes com pytest, fixtures e banco SQLite isolado.

## Decisoes de design

Os relacionamentos foram separados em `Screening` e `Reservation` porque a sessao representa o evento no tempo, enquanto a reserva representa a intencao de presenca de um fa. A fila de espera fica na reserva, nao na sessao, pois a posicao pertence ao participante e precisa ser unica por sessao.

Validators do Pydantic tratam regras que dependem apenas do payload, como nickname sem espaco e grupo nao entrar em fila. Regras que dependem do banco, como capacidade, estado atual, conflito de horario e classificacao indicativa, ficam na camada de servico.

A migration 2 foi necessaria porque, apos modelar capacidade, ficou claro que lotacao nao deveria rejeitar todo interessado. O dominio ganhou fila de espera ordenada; por isso entrou `waitlist_position` e uma constraint unica por sessao.

Em corrida simultanea para o ultimo lugar, o comportamento correto e confirmar apenas uma reserva. Em PostgreSQL, a decisao indicada para producao e bloquear a linha da sessao com `SELECT ... FOR UPDATE` ou usar controle otimista com `lock_version`. O projeto ja guarda `lock_version` nas transicoes; para alta concorrencia real, a reserva deve incrementar esse campo dentro de uma transacao serializavel.

## Cenarios de borda tratados

Entidade pai deletada com filhos ativos: sala com sessoes ativas nao e removida; primeiro a sessao precisa ser cancelada ou finalizada.

Recurso limitado chega a zero: a API calcula lugares disponiveis; se nao houver lugar, cria fila de espera somente para reserva individual com aceite explicito.

Entidade em estado terminal: `finished` e `cancelled` nao aceitam novas transicoes, evitando reabrir eventos encerrados.

Datas sobrepostas: sessoes ativas na mesma sala nao podem compartilhar qualquer intervalo de tempo.

Calculo derivado invalido: capacidade minima da sala e validada como `>= 1`, evitando divisao por zero na ocupacao.
