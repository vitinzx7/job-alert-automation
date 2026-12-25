# job-alert-automation

Procura vagas de TI de hora em hora e avisa por uma issue. Roda no GitHub Actions, sem servidor, sem senha e com o computador desligado.

Em construção: o script já busca, filtra e avisa as vagas novas, mas ainda não roda sozinho.

## Como vai funcionar

1. De hora em hora, o GitHub Actions cria uma máquina nova e roda o script.
2. O script lê a configuração: palavras, estado, vaga remota e nível.
3. Busca as vagas na Gupy.
4. Limpa o texto e filtra por nível, lugar e idade.
5. Descarta as vagas que já foram enviadas.
6. Confere o link de cada vaga nova.
7. Abre uma issue com a lista e só depois marca as vagas como enviadas.

## Escolhas do projeto

- O aviso é uma issue porque o GitHub já manda a notificação por e-mail. Assim o projeto não guarda senha.
- O aviso vem antes de salvar. Se algo falhar no meio, a vaga repete na hora seguinte, e repetir é melhor que perder.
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
