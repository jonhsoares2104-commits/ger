tarefas = []

def adicionar_tarefa():
    tarefa = input("Digite a nova tarefa: ")
    
    tarefas.append({
        "nome": tarefa,
        "concluida": False
    })

    print("\nTarefa adicionada com sucesso!\n")


def listar_tarefas():
    if not tarefas:
        print("\nNenhuma tarefa cadastrada!\n")
        return

    print("\n===== LISTA DE TAREFAS =====")

    for i, tarefa in enumerate(tarefas, start=1):
        status = "✔ Concluída" if tarefa["concluida"] else "✘ Pendente"

        print(f"{i}. {tarefa['nome']} - {status}")

    print()


def concluir_tarefa():
    listar_tarefas()

    try:
        numero = int(input("Digite o número da tarefa concluída: "))

        if 1 <= numero <= len(tarefas):
            tarefas[numero - 1]["concluida"] = True
            print("\nTarefa marcada como concluída!\n")
        else:
            print("\nNúmero inválido!\n")

    except ValueError:
        print("\nDigite um número válido!\n")


def remover_tarefa():
    listar_tarefas()

    try:
        numero = int(input("Digite o número da tarefa para remover: "))

        if 1 <= numero <= len(tarefas):
            removida = tarefas.pop(numero - 1)
            print(f"\nTarefa '{removida['nome']}' removida!\n")
        else:
            print("\nNúmero inválido!\n")

    except ValueError:
        print("\nDigite um número válido!\n")

while True:
    print("""
=================================
      GERENCIADOR DE TAREFAS
=================================
1 - Adicionar tarefa
2 - Listar tarefas
3 - Concluir tarefa
4 - Remover tarefa
5 - Sair
=================================
""")

    opcao = input("Escolha uma opção: ")

    if opcao == "1":
        adicionar_tarefa()

    elif opcao == "2":
        listar_tarefas()

    elif opcao == "3":
        concluir_tarefa()

    elif opcao == "4":
        remover_tarefa()

    elif opcao == "5":
        print("\nPrograma encerrado!")
        break

    else:
        print("\nOpção inválida!\n")