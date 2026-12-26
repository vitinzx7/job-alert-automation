# job-alert-automation

Procura vagas de TI na Gupy ao longo do dia e avisa por uma issue, que o GitHub manda por e-mail. Roda no GitHub Actions, sem servidor, sem senha e com o computador desligado.

## Como usar

1. Clique em **Use this template > Create a new repository**, dê um nome e escolha **Private**. Deixe "Include all branches" desmarcado, para não copiar as vagas que outra pessoa já recebeu.
2. No repositório novo, abra o `config.toml`, clique no lápis, preencha os quatro campos e salve com **Commit changes**.
3. Em **Actions > Vagas**, clique em **Run workflow**. O aviso chega em **Issues** e no seu e-mail, mesmo que não haja vaga nova.

Daí em diante ele roda sozinho e só avisa quando acha vaga nova. Cada aviso leva até 20 vagas, e as que sobrarem vão no próximo.

Use o template em vez do fork. No fork, o GitHub deixa o relógio e as issues desligados.

## Horário

O relógio está marcado para o minuto 17 de cada hora, mas o GitHub não garante o horário. Quando há muito uso, ele atrasa ou pula rodadas, então conte com algumas por dia. Uma rodada pulada não perde vaga: ela aparece na próxima, se ainda estiver aberta.

Num repositório privado, as rodadas saem da cota grátis da conta. Uma por hora gasta perto de 750 minutos por mês, e a cota cobre cerca de 2.000.

Num repositório público, as rodadas são grátis, mas o GitHub desliga o relógio depois de 60 dias sem atividade. Para religar, abra **Actions > Vagas** e clique em **Enable workflow**.

## Repositório público

A lista de vagas fica visível para todos. Três coisas ajudam:

- **Esconder a configuração.** Em **Settings > Secrets and variables > Actions**, crie o secret `CONFIG` com o mesmo texto que iria no `config.toml`. Ele vale no lugar do arquivo.
- **Impedir issue de estranhos.** Em **Settings > Features > Issues**, escolha **Collaborators only**. O robô continua avisando. Sem isso, qualquer pessoa pode abrir uma issue parecida com um link falso.
- **Conferir quem abriu a issue.** O aviso de verdade é aberto por `github-actions[bot]`.

## Vagas de uma IA (opcional)

O script só lê a Gupy. Uma IA com acesso ao GitHub pode procurar em outros sites e entregar o que achou para ele conferir e avisar. Sem ela, nada muda.

1. Crie a branch `ia` a partir da `main`.
2. Faça a IA gravar nela um arquivo novo por entrega, com a data e a hora no nome, como `ia/2026-12-26-1415.json`:

```json
[
  {
    "titulo": "Estágio em Suporte de TI",
    "empresa": "Empresa Exemplo",
    "lugar": "São Paulo",
    "link": "https://vagas.example/123",
    "publicada": "2026-12-20",
    "prazo": null,
    "motivo": "Aceita quem está no primeiro ano.",
    "alerta": "A página não diz o salário."
  }
]
```

Só `titulo`, `empresa` e `link` são obrigatórios. A gravação faz o script rodar na hora, sem esperar o relógio. Ele tira as repetidas e abre uma issue separada, com `[IA]` no título e a etiqueta `ia`.

O script confere se o link tem algum truque, mas não sabe se o site é confiável. Por isso o nome do site aparece ao lado do link. Dê à IA acesso só a este repositório e proteja a `main`, para ela não mexer no código.

## Se algo não sair como esperado

| O que aconteceu | O que fazer |
|---|---|
| A rodada ficou verde e nada chegou | Abra a rodada em **Actions**. Ela diz se falta preencher algo ou se não havia vaga nova. |
| A rodada ficou vermelha | Abra o passo "Procura as vagas e avisa". Ele diz o motivo. |
| A issue apareceu, mas o e-mail não | Em **Settings > Notifications** da sua conta, ligue o e-mail em "Participating". |
| Vieram poucas vagas | Use palavras curtas, como "suporte". O nível precisa estar no título da vaga. |
| Você quer receber tudo de novo | Apague o `enviadas.txt` na branch `dados`. As da IA ficam no `enviadas-ia.txt`. |

As palavras que identificam nível e área de TI ficam em [`job_alert/palavras.py`](job_alert/palavras.py).

## Como funciona

1. O GitHub Actions cria uma máquina nova e roda o script.
2. O script lê a configuração: palavras, estado, vaga remota e nível.
3. Busca as vagas na Gupy.
4. Limpa o texto e filtra por nível, lugar e idade.
5. Descarta as vagas que já foram enviadas.
6. Confere o link de cada vaga nova.
7. Abre uma issue com a lista e só depois marca as vagas como enviadas.

## Escolhas do projeto

- O aviso é uma issue porque o GitHub já manda a notificação por e-mail. Assim o projeto não guarda senha.
- O aviso vem antes de salvar. Se algo falhar no meio, a vaga repete na rodada seguinte, e repetir é melhor que perder.
- As vagas enviadas ficam num arquivo de texto na branch `dados`, separada do código. Não precisa de banco de dados, e o GitHub mostra cada mudança.
- Vaga com texto escondido ou link suspeito chega marcada, em vez de sumir.
- O script usa só a biblioteca padrão do Python.

## Rodar os testes

Precisa do Python 3.12 ou mais novo.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
python -m mypy
```

O `requirements-dev.txt` trava cada ferramenta pela versão e pelo hash. Para atualizar, mude a versão no `pyproject.toml` e rode o comando que está no topo do arquivo.

## Licença

[MIT](LICENSE)
