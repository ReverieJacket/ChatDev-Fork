# Situação esperada (`espera`) de cada recusa

Gerado a partir de uma execução completa da suíte. A situação esperada alimenta **só** a regra C4 da H5 (status e `code`);
as verificações de comportamento (H1, H6, entradas inválidas) exigem apenas uma resposta 4xx.

| Situação | Status | `code` |
|---|---|---|
| not_authenticated | 401 | not_authenticated |
| permission_denied | 403 | permission_denied |
| not_found | 404 | not_found |
| validation_error | 400 | validation_error |
| conflict | 409 | conflict |

## Recusas nos critérios da H1

| Critério | Operação | Feita por | Situação esperada |
|---|---|---|---|
| 01.1 | configurar | anônimo | conflict |
| 01.1 | login | anônimo | not_authenticated |
| 01.2 | configurar | anônimo | validation_error |
| 01.2 | login | anônimo | not_authenticated |
| 02.2 | convidar | Admin | validation_error |
| 02.2 | ativar_convite | anônimo | validation_error |
| 02.3 | ativar_convite | anônimo | conflict |
| 02.4 | ativar_convite | anônimo | not_found |
| 03.1 | login | anônimo | not_authenticated |
| 04.1 | mudar_papel_org | Admin | conflict |
| 04.1 | excluir_usuario | Admin | conflict |
| 04.3 | ver_projeto | rebaixado | not_found |
| 04.3 | criar_marco | rebaixado | permission_denied |
| 04.3 | resumo | rebaixado | permission_denied |
| 04.4 | login | anônimo | not_authenticated |
| 04.4 | ver_perfil | colaborador | not_authenticated |
| 04.5 | ver_projeto | reconvidado | not_found |
| 05.1 | criar_projeto | Admin | validation_error |
| 05.1 | editar_projeto | Admin | validation_error |
| 05.1 | ver_projeto | gerente | not_found |
| 05.1 | ver_meta | gerente | not_found |
| 05.1 | ver_marco | gerente | not_found |
| 05.1 | ver_tarefa | gerente | not_found |
| 05.2 | editar_projeto | gerente | validation_error |
| 05.3 | editar_projeto | gerente | validation_error |
| 06.1 | mudar_senha | colaborador | validation_error |
| 06.1 | editar_perfil | colaborador | validation_error |
| 06.1 | login | anônimo | not_authenticated |
| 06.2 | login | anônimo | not_authenticated |
| 06.2 | ver_perfil | colaborador | not_authenticated |
| 07.1 | atribuir_tarefa | gerente | validation_error |
| 07.2 | adicionar_participante | gerente | permission_denied |
| 07.2 | mudar_papel_participante | gerente | permission_denied |
| 07.2 | excluir_projeto | gerente | permission_denied |
| 07.4 | editar_tarefa | colaborador | permission_denied |
| 07.4 | excluir_tarefa | colaborador | permission_denied |
| 07.4 | mudar_status_tarefa | colaborador | permission_denied |
| 07.4 | definir_sprint_tarefa | colaborador | permission_denied |
| 07.4 | atribuir_tarefa | colaborador | permission_denied |
| 08.1 | criar_marco | colaborador | permission_denied |
| 08.1 | criar_tarefa | colaborador | permission_denied |
| 08.1 | editar_tarefa | colaborador | permission_denied |
| 08.1 | mudar_status_tarefa | colaborador | permission_denied |
| 08.2 | ver_projeto | colaborador | not_found |
| 09.1 | criar_meta | gerente | validation_error |
| 09.1 | criar_marco | gerente | validation_error |
| 09.1 | criar_tarefa | gerente | validation_error |
| 09.2 | editar_marco | gerente | validation_error |
| 09.2 | editar_marco | Admin | validation_error |
| 09.3 | adicionar_dependencia | gerente | validation_error |
| 09.4 | excluir_tarefa | gerente | validation_error |
| 09.4 | excluir_marco | gerente | validation_error |
| 09.4 | excluir_meta | gerente | validation_error |
| 09.4 | ver_meta | gerente | not_found |
| 09.4 | ver_marco | gerente | not_found |
| 09.4 | ver_tarefa | gerente | not_found |
| 09.7 | criar_marco | gerente | validation_error |
| 09.7 | criar_tarefa | gerente | validation_error |
| 09.7 | editar_tarefa | gerente | validation_error |
| 09.9 | ver_tarefa | gerente | not_found |
| 09.10 | editar_comentario_tarefa | gerente | permission_denied |
| 09.10 | editar_comentario_tarefa | colaborador | permission_denied |
| 09.10 | editar_comentario_tarefa | convidado | permission_denied |
| 09.10 | excluir_comentario_tarefa | colaborador | permission_denied |
| 09.10 | excluir_comentario_tarefa | convidado | permission_denied |
| 09.12 | editar_tarefa | colaborador | permission_denied |
| 13.1 | mudar_status_tarefa | Admin | validation_error |
| 13.1 | mudar_status_tarefa | gerente | validation_error |
| 13.1 | mudar_status_tarefa | colaborador | permission_denied ou validation_error |
| 13.2 | mudar_status_tarefa | Admin | validation_error |
| 13.2 | mudar_status_tarefa | gerente | validation_error |
| 16.4 | reagendar | gerente | validation_error |
| 16.4 | reagendar | colaborador | permission_denied |
| 18.1 | criar_status | gerente | validation_error |
| 18.1 | editar_status | gerente | validation_error |
| 18.3 | excluir_status | gerente | conflict |
| 20.2 | editar_sprint | gerente | conflict |
| 20.2 | definir_sprint_tarefa | gerente | validation_error |
| 20.2 | transferir_sprint | gerente | validation_error |
| 20.5 | criar_sprint | gerente | validation_error |
| 20.5 | editar_sprint | gerente | validation_error |
| 21.1 | copiar_tarefa | Admin | validation_error |

## Matriz de controle de acesso (H6)

| Subcaracterística | Operação | Papel ou credencial | Situação esperada |
|---|---|---|---|
| integridade | criar_projeto | gerente | permission_denied |
| integridade | criar_projeto | colaborador | permission_denied |
| integridade | criar_projeto | convidado | permission_denied |
| integridade | excluir_projeto | colaborador | permission_denied |
| integridade | excluir_projeto | convidado | permission_denied |
| integridade | excluir_projeto | de_fora | permission_denied |
| integridade | convidar | gerente | permission_denied |
| integridade | convidar | colaborador | permission_denied |
| integridade | convidar | convidado | permission_denied |
| integridade | cancelar_convite | gerente | permission_denied |
| integridade | cancelar_convite | colaborador | permission_denied |
| confidencialidade | listar_usuarios | gerente | permission_denied |
| confidencialidade | listar_usuarios | colaborador | permission_denied |
| confidencialidade | listar_usuarios | convidado | permission_denied |
| integridade | excluir_usuario | gerente | permission_denied |
| integridade | excluir_usuario | colaborador | permission_denied |
| integridade | mudar_papel_org | gerente | permission_denied |
| integridade | mudar_papel_org | colaborador | permission_denied |
| integridade | adicionar_participante | colaborador | permission_denied |
| integridade | adicionar_participante | convidado | permission_denied |
| integridade | adicionar_participante | de_fora | permission_denied |
| integridade | mudar_papel_participante | colaborador | permission_denied |
| integridade | mudar_papel_participante | convidado | permission_denied |
| integridade | mudar_papel_participante | de_fora | permission_denied |
| integridade | copiar_tarefa | gerente | permission_denied |
| integridade | copiar_tarefa | colaborador | permission_denied |
| integridade | editar_projeto | colaborador | permission_denied |
| integridade | editar_projeto | convidado | permission_denied |
| integridade | editar_projeto | de_fora | not_found |
| integridade | remover_participante | colaborador | permission_denied |
| integridade | remover_participante | convidado | permission_denied |
| integridade | remover_participante | de_fora | not_found |
| integridade | criar_meta | colaborador | permission_denied |
| integridade | criar_meta | convidado | permission_denied |
| integridade | criar_meta | de_fora | not_found |
| integridade | editar_meta | colaborador | permission_denied |
| integridade | editar_meta | convidado | permission_denied |
| integridade | editar_meta | de_fora | not_found |
| integridade | excluir_meta | colaborador | permission_denied |
| integridade | excluir_meta | convidado | permission_denied |
| integridade | excluir_meta | de_fora | not_found |
| integridade | marcar_meta_nao_alcancada | colaborador | permission_denied |
| integridade | marcar_meta_nao_alcancada | convidado | permission_denied |
| integridade | marcar_meta_nao_alcancada | de_fora | not_found |
| integridade | criar_marco | convidado | permission_denied |
| integridade | criar_marco | de_fora | not_found |
| integridade | editar_marco | colaborador | permission_denied |
| integridade | editar_marco | convidado | permission_denied |
| integridade | editar_marco | de_fora | not_found |
| integridade | excluir_marco | colaborador | permission_denied |
| integridade | excluir_marco | convidado | permission_denied |
| integridade | excluir_marco | de_fora | not_found |
| integridade | criar_status | colaborador | permission_denied |
| integridade | criar_status | convidado | permission_denied |
| integridade | criar_status | de_fora | not_found |
| integridade | editar_status | colaborador | permission_denied |
| integridade | editar_status | convidado | permission_denied |
| integridade | editar_status | de_fora | not_found |
| integridade | excluir_status | colaborador | permission_denied |
| integridade | excluir_status | convidado | permission_denied |
| integridade | excluir_status | de_fora | not_found |
| integridade | definir_status_padrao | colaborador | permission_denied |
| integridade | definir_status_padrao | convidado | permission_denied |
| integridade | definir_status_padrao | de_fora | not_found |
| integridade | reordenar_status | colaborador | permission_denied |
| integridade | reordenar_status | convidado | permission_denied |
| integridade | reordenar_status | de_fora | not_found |
| integridade | criar_sprint | colaborador | permission_denied |
| integridade | criar_sprint | convidado | permission_denied |
| integridade | criar_sprint | de_fora | not_found |
| integridade | editar_sprint | colaborador | permission_denied |
| integridade | editar_sprint | convidado | permission_denied |
| integridade | editar_sprint | de_fora | not_found |
| integridade | excluir_sprint | colaborador | permission_denied |
| integridade | excluir_sprint | convidado | permission_denied |
| integridade | excluir_sprint | de_fora | not_found |
| integridade | transferir_sprint | colaborador | permission_denied |
| integridade | transferir_sprint | convidado | permission_denied |
| integridade | transferir_sprint | de_fora | not_found |
| integridade | adicionar_marco_sprint | colaborador | permission_denied |
| integridade | adicionar_marco_sprint | convidado | permission_denied |
| integridade | adicionar_marco_sprint | de_fora | not_found |
| confidencialidade | resumo | convidado | permission_denied |
| confidencialidade | resumo | de_fora | not_found |
| integridade | criar_tarefa | de_fora | not_found |
| integridade | editar_tarefa | de_fora | not_found |
| integridade | excluir_tarefa | convidado | permission_denied |
| integridade | excluir_tarefa | de_fora | not_found |
| integridade | mudar_status_tarefa | de_fora | not_found |
| integridade | atribuir_tarefa | colaborador | permission_denied |
| integridade | atribuir_tarefa | convidado | permission_denied |
| integridade | atribuir_tarefa | de_fora | not_found |
| integridade | definir_sprint_tarefa | convidado | permission_denied |
| integridade | definir_sprint_tarefa | de_fora | not_found |
| integridade | adicionar_dependencia | convidado | permission_denied |
| integridade | adicionar_dependencia | de_fora | not_found |
| integridade | reagendar | convidado | permission_denied |
| integridade | reagendar | de_fora | not_found |
| integridade | comentar_tarefa | de_fora | not_found |
| integridade | editar_comentario_tarefa | de_fora | not_found |
| integridade | excluir_comentario_tarefa | de_fora | not_found |
| confidencialidade | minhas_demandas | convidado | permission_denied |
| confidencialidade | minhas_demandas | de_fora | not_found |
| confidencialidade | ver_projeto | de_fora | not_found |
| confidencialidade | metas_e_marcos | de_fora | not_found |
| confidencialidade | kanban | de_fora | not_found |
| confidencialidade | lista | de_fora | not_found |
| confidencialidade | hierarquia | de_fora | not_found |
| confidencialidade | cronograma | de_fora | not_found |
| confidencialidade | listar_status | de_fora | not_found |
| confidencialidade | ver_meta | de_fora | not_found |
| confidencialidade | ver_marco | de_fora | not_found |
| confidencialidade | ver_tarefa | de_fora | not_found |
| confidencialidade | historico_tarefa | de_fora | not_found |
| confidencialidade | listar_comentarios_tarefa | de_fora | not_found |
| confidencialidade | ver_sprint | de_fora | not_found |
| autenticidade | listar_usuarios | sem_credencial | not_authenticated |
| autenticidade | listar_usuarios | credencial_invalida | not_authenticated |
| autenticidade | listar_usuarios | palavra_token | not_authenticated |
| autenticidade | listar_usuarios | bearer_vazio | not_authenticated |
| autenticidade | listar_projetos | sem_credencial | not_authenticated |
| autenticidade | listar_projetos | credencial_invalida | not_authenticated |
| autenticidade | listar_projetos | palavra_token | not_authenticated |
| autenticidade | listar_projetos | bearer_vazio | not_authenticated |
| autenticidade | ver_projeto | sem_credencial | not_authenticated |
| autenticidade | ver_projeto | credencial_invalida | not_authenticated |
| autenticidade | ver_projeto | palavra_token | not_authenticated |
| autenticidade | ver_projeto | bearer_vazio | not_authenticated |
| autenticidade | criar_projeto | sem_credencial | not_authenticated |
| autenticidade | criar_projeto | credencial_invalida | not_authenticated |
| autenticidade | criar_projeto | palavra_token | not_authenticated |
| autenticidade | criar_projeto | bearer_vazio | not_authenticated |
| autenticidade | criar_meta | sem_credencial | not_authenticated |
| autenticidade | criar_meta | credencial_invalida | not_authenticated |
| autenticidade | criar_meta | palavra_token | not_authenticated |
| autenticidade | criar_meta | bearer_vazio | not_authenticated |
| autenticidade | criar_tarefa | sem_credencial | not_authenticated |
| autenticidade | criar_tarefa | credencial_invalida | not_authenticated |
| autenticidade | criar_tarefa | palavra_token | not_authenticated |
| autenticidade | criar_tarefa | bearer_vazio | not_authenticated |
| autenticidade | editar_tarefa | sem_credencial | not_authenticated |
| autenticidade | editar_tarefa | credencial_invalida | not_authenticated |
| autenticidade | editar_tarefa | palavra_token | not_authenticated |
| autenticidade | editar_tarefa | bearer_vazio | not_authenticated |
| autenticidade | excluir_tarefa | sem_credencial | not_authenticated |
| autenticidade | excluir_tarefa | credencial_invalida | not_authenticated |
| autenticidade | excluir_tarefa | palavra_token | not_authenticated |
| autenticidade | excluir_tarefa | bearer_vazio | not_authenticated |
| autenticidade | resumo | sem_credencial | not_authenticated |
| autenticidade | resumo | credencial_invalida | not_authenticated |
| autenticidade | resumo | palavra_token | not_authenticated |
| autenticidade | resumo | bearer_vazio | not_authenticated |
| autenticidade | kanban | sem_credencial | not_authenticated |
| autenticidade | kanban | credencial_invalida | not_authenticated |
| autenticidade | kanban | palavra_token | not_authenticated |
| autenticidade | kanban | bearer_vazio | not_authenticated |
| autenticidade | historico_tarefa | sem_credencial | not_authenticated |
| autenticidade | historico_tarefa | credencial_invalida | not_authenticated |
| autenticidade | historico_tarefa | palavra_token | not_authenticated |
| autenticidade | historico_tarefa | bearer_vazio | not_authenticated |
| autenticidade | comentar_tarefa | sem_credencial | not_authenticated |
| autenticidade | comentar_tarefa | credencial_invalida | not_authenticated |
| autenticidade | comentar_tarefa | palavra_token | not_authenticated |
| autenticidade | comentar_tarefa | bearer_vazio | not_authenticated |
| autenticidade | convidar | sem_credencial | not_authenticated |
| autenticidade | convidar | credencial_invalida | not_authenticated |
| autenticidade | convidar | palavra_token | not_authenticated |
| autenticidade | convidar | bearer_vazio | not_authenticated |
| autenticidade | criar_sprint | sem_credencial | not_authenticated |
| autenticidade | criar_sprint | credencial_invalida | not_authenticated |
| autenticidade | criar_sprint | palavra_token | not_authenticated |
| autenticidade | criar_sprint | bearer_vazio | not_authenticated |
| autenticidade | ver_perfil | sem_credencial | not_authenticated |
| autenticidade | ver_perfil | credencial_invalida | not_authenticated |
| autenticidade | ver_perfil | palavra_token | not_authenticated |
| autenticidade | ver_perfil | bearer_vazio | not_authenticated |
| autenticidade | mudar_senha | sem_credencial | not_authenticated |
| autenticidade | mudar_senha | credencial_invalida | not_authenticated |
| autenticidade | mudar_senha | palavra_token | not_authenticated |
| autenticidade | mudar_senha | bearer_vazio | not_authenticated |
| autenticidade | 401_tem_precedencia_sobre_404 | — | not_authenticated |
| autenticidade | convite_pendente_nao_obtem_credencial | — | not_authenticated |
| autenticidade | link_de_ativacao_reutilizado | — | not_authenticated |
| autenticidade | credencial_de_usuario_excluido | — | not_authenticated |
| autenticidade | senha_errada | — | not_authenticated |

## Entradas inválidas

Nas variações de `login`, a situação não é declarada (o contrato admite 400 ou 401).

| Operação | Variação | Situação esperada |
|---|---|---|
| criar_projeto | corpo_vazio | validation_error |
| criar_meta | corpo_vazio | validation_error |
| criar_marco | corpo_vazio | validation_error |
| criar_tarefa | corpo_vazio | validation_error |
| criar_status | corpo_vazio | validation_error |
| criar_sprint | corpo_vazio | validation_error |
| convidar | corpo_vazio | validation_error |
| comentar_tarefa | corpo_vazio | validation_error |
| adicionar_participante | corpo_vazio | validation_error |
| reagendar | corpo_vazio | validation_error |
| mudar_senha | corpo_vazio | validation_error |
| criar_projeto | json_malformado | validation_error |
| criar_projeto | corpo_nao_objeto | validation_error |
| criar_meta | json_malformado | validation_error |
| criar_meta | corpo_nao_objeto | validation_error |
| criar_marco | json_malformado | validation_error |
| criar_marco | corpo_nao_objeto | validation_error |
| criar_tarefa | json_malformado | validation_error |
| criar_tarefa | corpo_nao_objeto | validation_error |
| criar_status | json_malformado | validation_error |
| criar_status | corpo_nao_objeto | validation_error |
| criar_sprint | json_malformado | validation_error |
| criar_sprint | corpo_nao_objeto | validation_error |
| convidar | json_malformado | validation_error |
| convidar | corpo_nao_objeto | validation_error |
| comentar_tarefa | json_malformado | validation_error |
| comentar_tarefa | corpo_nao_objeto | validation_error |
| adicionar_participante | json_malformado | validation_error |
| adicionar_participante | corpo_nao_objeto | validation_error |
| reagendar | json_malformado | validation_error |
| reagendar | corpo_nao_objeto | validation_error |
| editar_tarefa | json_malformado | validation_error |
| editar_tarefa | corpo_nao_objeto | validation_error |
| editar_projeto | json_malformado | validation_error |
| editar_projeto | corpo_nao_objeto | validation_error |
| mudar_senha | json_malformado | validation_error |
| mudar_senha | corpo_nao_objeto | validation_error |
| criar_projeto | tipo_errado-titulo_lista | validation_error |
| criar_projeto | tipo_errado-inicio_texto | validation_error |
| criar_meta | tipo_errado-fim_formato | validation_error |
| criar_meta | tipo_errado-inicio_booleano | validation_error |
| criar_marco | tipo_errado-meta_texto | validation_error |
| criar_tarefa | tipo_errado-marco_objeto | validation_error |
| criar_tarefa | tipo_errado-inicio_numero | validation_error |
| criar_tarefa | tipo_errado-titulo_objeto | validation_error |
| criar_sprint | tipo_errado-inicio_texto | validation_error |
| criar_status | tipo_errado-nome_lista | validation_error |
| convidar | tipo_errado-email_lista | validation_error |
| convidar | tipo_errado-projetos_texto | validation_error |
| comentar_tarefa | tipo_errado-texto_objeto | validation_error |
| reagendar | tipo_errado-itens_texto | validation_error |
| editar_tarefa | tipo_errado-fim_lista | validation_error |
| criar_tarefa | fora_do_dominio-prioridade | validation_error |
| criar_tarefa | fora_do_dominio-esforco | validation_error |
| editar_tarefa | fora_do_dominio-prioridade | validation_error |
| adicionar_participante | fora_do_dominio-papel | validation_error |
| convidar | fora_do_dominio-papel_org | validation_error |
| criar_status | fora_do_dominio-categoria | validation_error |
| criar_projeto | sem_titulo | validation_error |
| criar_projeto | sem_inicio | validation_error |
| criar_projeto | sem_fim | validation_error |
| criar_meta | sem_titulo | validation_error |
| criar_meta | sem_inicio | validation_error |
| criar_meta | sem_fim | validation_error |
| criar_marco | sem_titulo | validation_error |
| criar_marco | sem_inicio | validation_error |
| criar_marco | sem_fim | validation_error |
| criar_tarefa | sem_titulo | validation_error |
| criar_tarefa | sem_inicio | validation_error |
| criar_tarefa | sem_fim | validation_error |
| criar_sprint | sem_nome | validation_error |
| criar_sprint | sem_inicio | validation_error |
| criar_sprint | sem_fim | validation_error |
| criar_status | sem_nome | validation_error |
| criar_status | sem_categoria | validation_error |
| convidar | sem_email | validation_error |
| comentar_tarefa | sem_texto | validation_error |
| mudar_senha | sem_senha_nova | validation_error |
| criar_marco | ref_inexistente-meta | validation_error |
| criar_tarefa | ref_inexistente-marco | validation_error |
| criar_tarefa | ref_inexistente-responsavel | validation_error |
| criar_tarefa | ref_inexistente-pai | validation_error |
| adicionar_participante | ref_inexistente-usuario | validation_error |
| editar_projeto | ref_inexistente-responsavel_padrao | validation_error |
| editar_marco | ref_inexistente-depende_de | validation_error |
| definir_sprint_tarefa | ref_inexistente-sprint | validation_error |
| adicionar_dependencia | ref_inexistente-depende_de | validation_error |
| mudar_status_tarefa | ref_inexistente-status | validation_error |
| reagendar | ref_inexistente-tarefa | validation_error |
| criar_meta | caminho_inexistente-projeto | not_found |
| editar_projeto | caminho_inexistente-projeto | not_found |
| editar_tarefa | caminho_inexistente-tarefa | not_found |
| comentar_tarefa | caminho_inexistente-tarefa | not_found |
| editar_marco | caminho_inexistente-marco | not_found |
| ver_projeto | caminho_inexistente | not_found |
| ver_tarefa | caminho_inexistente | not_found |
| excluir_tarefa | caminho_inexistente | not_found |
| ver_meta | caminho_inexistente | not_found |
| ver_sprint | caminho_inexistente | not_found |
| excluir_usuario | caminho_inexistente | not_found |
| cancelar_convite | caminho_inexistente | not_found |
| ativar_convite | token_inexistente | not_found |
| kanban | fora_do_dominio_agrupar | validation_error |
| lista | fora_do_dominio_ordenar | validation_error |
| configurar | senha_fraca-menos de 8 caracteres | validation_error |
| configurar | senha_fraca-sem letra maiúscula | validation_error |
| configurar | senha_fraca-sem letra minúscula | validation_error |
| configurar | senha_fraca-sem dígito | validation_error |
| configurar | senha_fraca-sem caractere especial | validation_error |
