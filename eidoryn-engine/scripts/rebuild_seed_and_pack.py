import json, pathlib, copy
ROOT=pathlib.Path(__file__).resolve().parents[1]; (ROOT/'data').mkdir(exist_ok=True);(ROOT/'docs').mkdir(exist_ok=True);(ROOT/'maps').mkdir(exist_ok=True);(ROOT/'tests').mkdir(exist_ok=True);(ROOT/'examples').mkdir(exist_ok=True)
seed=json.loads((ROOT/'data/world_seed_v1.json').read_text())
seed['version']='2.0.0';seed['world_start'].update({'calendar':'Ciclo das Marés 365 dias; ano 843 da Concordância; inicial 17 de Brotar, 07:20, Primavera','start_location':'loc_passagem','player_skill':'unselected','player_name':'unselected'})
changes={
'skill_matter':('CREATION — Gênese', 'Criar matéria e objetos a partir do nada, e depois aprender a moldar ou alterar o que já existe. O poder funciona desde o início; o domínio da complexidade amadurece com informação, intenção e experimentação. Nunca vira ilimitado em conhecimento automaticamente.'),
'skill_gap':('TIME STOP — Intervalo Soberano', 'Suspender o tempo em um domínio escolhido e liberá-lo à vontade. Não há cooldown arbitrário. Alvos, consciência e efeitos externos obedecem regras de interação fixadas no primeiro uso e registradas; paradoxos não são resolvidos por conveniência do narrador.'),
'skill_sky':('METEOR — Queda Celeste', 'Convocar meteoros e controlar a intensidade e o vetor do impacto, desde demonstrações pequenas até feitos colossais. O poder não é limitado por falta de mana inventada; consequências físicas e políticas são reais.'),
'skill_bond':('DRAGON LORD — Voz Soberana', 'Compreender a língua dracônica, convocar dragões e dar ordens efetivas desde o início. Dragões mantêm sua identidade, sua memória e as reações às ordens, mas o comando não depende de amizade, prova ou pacto prévio.'),
'skill_vault':('INFINITE TREASURY — Tesouro Infinito', 'Acessar um arsenal dimensional vastíssimo de armas, ferramentas, riquezas e maravilhas. É poderoso desde o princípio; nem todo objeto aparece acompanhado da sua história, instruções de uso ou lealdade de terceiros.')}
for e in seed['entities']:
 if e['id'] in changes:
  e['name'],e['lore']['summary']=changes[e['id']]
seed['world_premise']='Uma realidade de alta fantasia viva, plural e colossal; cinco leis conhecidas e uma Sexta Lei misteriosa. Um viajante da Terra chega com uma entre cinco faculdades extraordinárias. Não é RPG numérico: é história contínua e responsiva com mundo independente, relações, consequências e agência total.'
(ROOT/'data/world_seed_v2.json').write_text(json.dumps(seed,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

additional=[]
def add(id,kind,name,summary,region=None,role=None, secrets=None, location=None,goal=None,**other):
 lore={'summary':summary}
 if region:lore['region_id']=region
 if role:lore['role']=role
 if secrets:lore['gm_only']=secrets
 lore.update(other)
 state={}
 if location: state['location']=location
 if goal: state['goal']=goal
 additional.append({'id':id,'kind':kind,'name':name,'lore':lore,'state':state})
# Polities and anchors: sovereigns are a limited public subset, not the global NPC population.
add('loc_vigia_sul','location','Vigília do Sul','Fortaleza-portão entre os Campos de Miravel e a estrada do litoral; abriga faroleiros, estalagens, uma academia de cavaleiros e refugiados de escaramuças.', 'reg_valemir', geo='49,43')
add('loc_lago_sono','location','Lago do Sono Azul','Bacia de águas claras, carpas luminosas e casas sobre estacas; viajantes contam sonhos recorrentes sem saber se são presságios.', 'reg_valemir', geo='45,48')
add('loc_haven','location','Havendre, Cidade dos Sete Sinos','Capital da Coroa de Auren, com bairros marítimos, salões reais, teatros e subsolos anteriores ao reino.', 'reg_valemir', geo='53,39')
add('loc_torre_vigias','location','Torre dos Vigias Antigos','Torre branca em ruínas sobre um penhasco. A sua luz não acende desde a Noite das Portas.', 'reg_asterfall', geo='75,32')
add('loc_khazar','location','Khazar das Mil Forjas','Cidadela subterrânea de Dhorin, alquimistas e artífices; a montanha tem estatuto político próprio.', 'reg_dravun', geo='65,51')
add('loc_coroal','location','Coroal, a Floresta-Catedral','Conjunto de cidades suspensas, salões radiculares e jardins de memória; nenhum governo único representa todos os elyrianos.', 'reg_letha', geo='58,63')
add('loc_ponte_aurora','location','Ponte da Aurora Partida','Arco de pedra sobre o rio Iriden, lugar de romarias, comerciantes e juramentos antigos. Possível entrada sem caminho predeterminado.', 'reg_valemir', geo='48,45')
add('loc_mercado_ventos','location','Mercado dos Quatro Ventos','Bairro viajante de mercadores, curandeiros, cozinheiras, músicos, estudiosos e artesãos, com calendário de feiras rotativas.', 'reg_valemir', geo='51,46')
add('fac_auren','faction','Coroa de Auren','Monarquia parlamentar de Valemir; herdeiros, conselhos regionais e guildas disputam sucessão e direitos de passagem.', 'reg_valemir')
add('fac_vesper','faction','Império de Vespera','Império oriental multiespécie que governa províncias marítimas e interiores por uma mistura de tratados, exércitos e elites locais.', 'reg_asterfall')
add('fac_thorns','faction','Ordem da Coroa de Espinhos','Liga religiosa-militar que afirma proteger a fronteira entre mortais e o sobrenatural; fraturas internas sobre métodos e autoridade.', 'reg_valemir')
add('fac_obscura','faction','Círculo das Últimas Lanternas','Rede clandestina que coleciona memórias de cidades desaparecidas; parte é ciência, parte é fanatismo.', 'reg_asterfall')
add('fac_freecities','faction','Aliança das Cidades Abertas','Rede de comunas e portos comerciais sem governo central; debate autonomia, migração e cobrança de passagem.', 'reg_caldria')
add('fac_sky','faction','Arquivos do Firmamento','Observadores independentes que registram fenômenos celestes, ciclos das luas, dragões errantes e falhas de constelação.', 'reg_namar')
add('npc_elys','npc','Rainha Elys IV de Auren','Rainha de 41 anos, inteligente e afetuosa com os filhos; governa sob pressão de tratados e de uma sucessão contestada.',role='Rainha de Auren',location='loc_haven',goal='preservar a união das cidades sem abolir seus conselhos')
add('npc_marek','npc','Príncipe Marek Valcar','Herdeiro que rejeita tornar-se símbolo de guerra; excelente duelista e péssimo diplomata, por escolha consciente.',role='Príncipe de Auren',location='loc_haven',goal='reconciliar cidades fronteiriças antes da próxima votação de tributos')
add('npc_vespara','npc','Imperatriz Vespera IX','Imperatriz erudita, austera e política; investe em observatórios e fronteiras, sem reduzir as províncias à guerra.',role='Imperatriz de Vespera',location='loc_torre_vigias',goal='impedir que descobertas antigas desestabilizem os tratados')
add('npc_vaelor','npc','Rei Vaelor, do Inverno Alto','Rei eleito das passagens setentrionais por cinco invernos; mantém justiça feroz e acordos difíceis com caravanas.',role='Rei das Passagens',location='loc_fornalha',goal='evitar que a extração de âmbar viole territórios ancestrais')
add('npc_irwen','npc','Arquidruidesa Irwen Thal','Líder de uma das muitas assembleias florestais; trabalha por compromissos interculturais sem submissão política.',role='Arquidruidesa',location='loc_coroal',goal='renovar um juramento ambiental renegociável')
add('npc_kaev','npc','Kaev, o Último Astrônomo','Antigo conselheiro que lembra uma constelação apagada. Gentil em público, evasivo quando perguntam sobre a própria idade.',role='Sábio errante',location='loc_ravia',goal='encontrar prova contra sua lembrança mais antiga')
add('npc_oriana','npc','Oriana Vale','Jovem guardiã de pontes, brincalhona e incorruptível à própria maneira; conhece o comércio local mas não os segredos do mundo.',role='Guarda de passagem',location='loc_passagem',goal='proteger as caravanas sem virar instrumento de cobrança abusiva')
add('npc_theron','npc','Theron Hask','Comerciante ambicioso com duas filhas e uma dívida ilegal; é capaz de atos generosos e escolhas ruins.',role='Mercador',location='loc_mercado_ventos',goal='manter a cooperativa viva contra um monopólio')
add('npc_sevra','npc','Sevra, a Cantora de Cinzas','Figura procurada que desmantela coleções antigas e devolve relíquias; heroína para alguns e terrorista para outros.',role='Antagonista circunstancial',location='loc_vigia_sul',goal='destruir um artefato que julga perigoso')
add('npc_sariel','npc','Sariel dos Nove Picos','Dragão de escamas negro-azuladas e fala precisa; guarda bibliotecas de pactos mas não considera humanos inferiores.',role='Dragão ancestral',location='loc_khazar',goal='recuperar um juramento apagado por uma guerra antiga')
add('npc_lyrath','npc','Lyrath, Aurora das Profundezas','Grande dragonesa marinha, comerciante e guardiã de ninhos; negocia com pescadores e detesta oferendas feitas por medo.',role='Dragonesa das marés',location='loc_maralma',goal='proteger a rota migratória das criaturas oceânicas')
add('npc_ovar','npc','Ovar, o Montanhês de Luz','Criatura titânica de corpo rochoso vista a cada algumas décadas; seu movimento altera cursos de rios.',role='Guardião primordial',location='loc_fornalha',goal='indeterminado; não atribuir intenção sem evidência')
add('npc_anelis','npc','Anelis dos Sete Rostos','Ser feérico multifacetado, com pactos locais e humor imprevisível; não pode ser tratado como divindade onisciente.',role='Emissário feérico',location='loc_coroal',goal='proteger rotas entre mundos sem violência indiscriminada')
add('npc_khyra','npc','Khyra, a Loba de Vidro','Bestial mítica de cauda prismática; guardiã de um vale e mãe de três filhotes recém-nascidos.',role='Guardião animal',location='loc_lago_sono',goal='manter seu território livre de caçadores')
add('npc_halwen','npc','Halwen, Mestre das Lanças','Veterano celebrado como herói de uma guerra que ele não entende por completo; luta para permanecer humano.',role='Herói da Fronteira',location='loc_vigia_sul',goal='evitar que aprendizes repitam seus erros')
add('npc_ilsa','npc','Ilsa dos Faróis','Capitã costeira considerada pirata pela Liga do Sal e da Vela; protege refugiados e vende informações por preços justos.',role='Antagonista/aliada variável',location='loc_sereia',goal='expor um acordo corrupto sem sacrificar sua tripulação')
add('cre_beetle','creature','Besouro-lanterna','Inseto benigno cuja bioluminescência acompanha a salinidade; crianças os criam em jardins.',biome='vales e manguezais')
add('cre_fox','creature','Raposa dos Sinos','Pequeno mamífero curioso e inteligente; aparece nos campos cultivados e rouba frutas, não almas.',biome='Valemir')
add('cre_hart','creature','Cervo da Bruma Alta','Grande cervídeo de chifres pálidos, migratório, dócil fora de época de reprodução.',biome='Letha')
add('cre_leviathan','creature','Leviatã das Sete Correntes','Espécie colossal que cruza os abismos oceânicos uma vez a cada ciclo desconhecido. A existência é documentada, mas hábitos são pouco compreendidos.',biome='abismo de Talassar')
add('cre_manticore','creature','Mantícora de Ferro','Predador territorial e inteligente. Perigoso, mas não maligno; evita populações quando há alimento.',biome='Dravun')
add('cre_golem','creature','Golem do Granito Vivo','Autômato de pedreira; algumas linhagens demonstram autonomia jurídica e reivindicam salários.',biome='Novácria, Dravun')
add('myth_keepers','myth','Os Sete Guardiões do Limiar','Tradição de sete entidades associadas a ciclos ambientais e fronteiras da vida; o número, a identidade e o papel real são debatidos.',role='Cosmologia disputada')
add('myth_dawn','myth','A Senhora do Primeiro Nome','Divindade cultuada em santuários comunitários; teólogos discordam se é pessoa, força ou título herdado.',role='Culto religioso')
add('myth_salt','myth','O Deus Que Navega Sem Navio','Divindade ou lenda marítima sobre promessas e liberdade; seus templos são também abrigos para viajantes.',role='Culto religioso')
add('myth_void','myth','O Inominado Entre as Estrelas','Hipótese teológica e astronômica controversa, não um fato confirmado sobre o cosmos.',role='Enigma')
clocks=[
 {'id':'clock_throne','name':'Debate da sucessão de Auren','owner':'fac_auren','total':8,'rate':0,'visibility':'public','description':'Não estabelece vitória antecipada; avança por decisões de conselhos, disputas e informação nova','advance_on':'conselho real, voto, acordo, crise ou evento político plausível'},
 {'id':'clock_seaways','name':'Crise das Rotas de Caldria','owner':'fac_salt','total':6,'rate':0,'visibility':'public','description':'A tensão comercial evolui por marés, negociadores, bloqueios e acordos','advance_on':'escassez, tarifas, tempestade ou ação diplomática'},
 {'id':'clock_starmap','name':'Inconsistência dos mapas celestes','owner':'fac_sky','total':8,'rate':0,'visibility':'gm_only','description':'Evidências são coletadas por astrônomos e exploradores','advance_on':'observações verificáveis e pesquisa'},
 {'id':'clock_relic','name':'Coleta clandestina de relíquias','owner':'fac_obscura','total':6,'rate':0,'visibility':'gm_only','description':'Rede busca peças; ações podem ser detidas ou transformadas','advance_on':'contrabando, descoberta e investigação'},
 {'id':'clock_dragon','name':'Conselho das Velhas Asas','owner':'fac_wyrm','total':8,'rate':0,'visibility':'rumor','description':'Dragões decidem se renovam tratados de passagem','advance_on':'encontros, quebrar de promessas, pressão ecológica'},
 {'id':'clock_veil','name':'O eco do Sexto Sino','owner':'fac_watch','total':12,'rate':0,'visibility':'gm_only','description':'Arco longuíssimo; nunca obriga catástrofe em prazo fixo','advance_on':'descoberta de evidências, não calendário automático'}]
pack={
 'pack_version':'2.0.0',
 'premise':'EIDORYN — A Sexta Lei; isekai e fantasia épica participativa; história vivida, não RPG numérico',
 'initial_status':'PRE_GAME',
 'canon_policy':{'known':'fato comprovado','rumored':'boato com fonte','hidden':'verdade de autor inacessível à narração até descoberta','unresolved':'ainda não fixado; resolver por prova e decisão; jamais fingir plano antigo'},
 'opening':{'in_world':'Ano 843 da Concordância, 17 de Brotar, 07:20','absolute_day':16,'start_location':'loc_passagem','notes':'A chegada do viajante não foi narrada; o tempo inicial marca apenas a primeira cena possível, nunca o lançamento automático da história.'},
 'skills':[
  {'id':'skill_sky','key':'1','original_inspiration':'METEOR','pt':'QUEDA CELESTE','promise':'Invocar meteoros e dominar seu trajeto.','rule':'Invocação real desde o início; escala extraordinária; consequências de impacto, rumores e política; o poder não desaparece por conveniência.'},
  {'id':'skill_gap','key':'2','original_inspiration':'TIME STOP','pt':'INTERVALO SOBERANO','promise':'Parar o tempo até decidir libertá-lo.','rule':'O tempo suspenso não envelhece; o protagonista conserva agência; interações entre zona parada e ativa seguem uma regra registrada ao primeiro uso; sem recarga inventada.'},
  {'id':'skill_bond','key':'3','original_inspiration':'DRAGON LORD','pt':'VOZ SOBERANA','promise':'Comandar dragões de verdade, convocá-los e comunicar-se com suas linhagens desde o início.','rule':'A autoridade de comando funciona desde o início; dragões obedecem às ordens efetivas, sem prova ou amizade prévia. Preservam personalidade, memória, história e relações, inclusive suas reações e consequências éticas após a ordem. Não retirar obediência com exceção tardia de roteiro.'},
  {'id':'skill_matter','key':'4','original_inspiration':'CREATION','pt':'GÊNESE','promise':'Criar objetos e matéria do nada.','rule':'Criação imediata de itens e estruturas possíveis de descrever; seres conscientes genuínos não são simples itens; conhecimento de mecanismos avançados precisa ser desenvolvido.'},
  {'id':'skill_vault','key':'5','original_inspiration':'INFINITE TREASURY','pt':'TESOURO INFINITO','promise':'Abrir um cofre dimensional de riquezas e ferramentas lendárias.','rule':'Acesso abundante desde o início; itens ainda têm uso, procedência e efeitos sociais; evitar preço/cooldown arbitrário.'}
 ],
 'choice_policy':{'default':3,'minimum':0,'maximum':8,'special':'sob solicitação ou quando verdadeiramente útil','free_action':True,'narrator_no_forced_menu':True},
 'calendar':{'name':'Ciclo das Marés','year':843,'weekday_names':['Luar','Alva','Brasa','Vento','Raiz','Maré','Repouso'],'months':['Brotar','Céu-Claro','Florália','Solmaior','Marés-Altas','Dourafogo','Vindima','Cobre','Ventosul','Névoas','Noite-Longa','Geada'],'days_per_month':30,'days_of_veil':5,'season_months':{'Primavera':[1,2,3],'Verão':[4,5,6],'Outono':[7,8,9],'Inverno':[10,11,12]},'day_0':{'year':843,'month':1,'day':1,'weekday_index':0},'minutes_per_day':1440,'veil_days_after_month':12,'leap_cycle':'Sem ano bissexto no calendário civil; astrônomos ajustam equinócios por observação; não gerar dias adicionais espontaneamente'},
 'regions_powers':[
  {'id':'reg_valemir','polities':['Coroa de Auren','Cidades Livres de Orvald','Senhorios de Miravel'],'climate':'temperado; primavera úmida','theme':'sucessão, feiras, fronteiras de antigas juramentações'},
  {'id':'reg_caldria','polities':['Liga do Sal e da Vela','Aliança das Cidades Abertas'],'climate':'marítimo, ventoso','theme':'rotas, pirataria, faróis, navios e cidades portuárias'},
  {'id':'reg_letha','polities':['Assembleias dos Jardins','Círculos do Rio Alto'],'climate':'florestas frias e úmidas','theme':'raízes, espíritos, pactos e civilizações sob dossel'},
  {'id':'reg_dravun','polities':['Conclave das Alturas','Casas Forjadoras','Reino das Passagens'],'climate':'alpino','theme':'dragões, artefatos, montanhas e cidades subterrâneas'},
  {'id':'reg_novacria','polities':['Cidades do Prisma','Distritos Independentes'],'climate':'temperado seco','theme':'tecnomagia, progresso, exploração trabalhista e academias'},
  {'id':'reg_namar','polities':['Sete Fontes','Caravanas do Firmamento'],'climate':'árido, oásis','theme':'astronomia, bibliotecas, dunas cantantes'},
  {'id':'reg_talassar','polities':['Pacto das Sete Marés','Arquipélagos Livres'],'climate':'tropical oceânico','theme':'maré, leviatãs, anfíbios e travessias de longa distância'},
  {'id':'reg_asterfall','polities':['Províncias de Vespera','Cidades do Observatório'],'climate':'planalto frio','theme':'cicatrizes celestes, heresia e expedições'},
  {'id':'reg_veil','polities':['não cartografados'],'climate':'desconhecido','theme':'escala não revelada e fronteiras reais de conhecimento'}
 ],
 'history_anchors':[
  {'year':-3010,'title':'Era dos Primeiros Nomes','known':'mitos contraditórios sobre o surgimento das línguas e deuses'},
  {'year':-1560,'title':'Marcha dos Gigantes','known':'ruínas e corredores de pedra provam movimentos de seres colossais'},
  {'year':-721,'title':'A Grande Ruptura','known':'documentos e geologia sugerem reorganização do céu e das rotas; causa disputada'},
  {'year':-287,'title':'Guerra das Três Coroas','known':'armistício substituiu duas coroas; sobreviventes contaram histórias diferentes'},
  {'year':0,'title':'Concordância das Marés','known':'adoção civil do calendário comum por redes comerciais'},
  {'year':423,'title':'Tratados dos Picos','known':'acordos entre dragões, cidades de montanha e caravanas'},
  {'year':663,'title':'Consolidação dos Faróis','known':'criação dos faróis mercantes costeiros'},
  {'year':771,'title':'A Guerra das Cinzas Frias','known':'conflito regional deixou heróis vivos, refugiados e dívidas jurídicas'},
  {'year':843,'title':'Presente — As Estradas Abertas','known':'em vez de guerra final marcada, múltiplas tensões permanecem abertas'}
 ],
 'additional_entities':additional,
 'clocks':clocks,
 'initial_intersections':[
  {'id':'inter_crossing','trigger':'caravanas bloqueadas por uma tarifa nova','place':'loc_passagem','different_paths':['dialogar com guardas','investigar documento','ignorar e viajar por outro caminho','construir passagem alternativa']},
  {'id':'inter_hero','trigger':'um herói famoso aparece derrotado por uma vergonha pública, não por uma batalha','place':'loc_vigia_sul','different_paths':['amizade','rivalidade','indiferença','ajuda indireta']},
  {'id':'inter_map','trigger':'mapa antigo contradiz uma estrada conhecida','place':'loc_ponte_aurora','different_paths':['procurar cartógrafos','viajar','levar à universidade','arquivar como rumor']},
  {'id':'inter_queen','trigger':'notícia incompleta de sucessão chega por mercadores','place':'loc_mercado_ventos','different_paths':['interferir politicamente','beneficiar o comércio','não se envolver','investigar fonte']},
  {'id':'inter_dragon','trigger':'sombra imensa passa sobre a cordilheira, mas pode ser um fenômeno climático','place':'loc_passagem','different_paths':['segui-la','registrar','continuar rotina','procurar testemunhas']}
 ],
 'cosmology':{'deities':'cultos diversos, sem confundir fé e fato','primordials':'criaturas ancestrais de influência ecológica e cultural; não apenas chefões','mortality':'vida e morte com impacto duradouro, sem ressurreição arbitrária','moon_count':2,'moons':['Selene, Lua Clara','Véora, Lua Rubra'],'astronomy':'duas luas e temporadas de maré; nenhum cálculo orbital sem dado definido','age_scale':'décadas e gerações, descoberta não pode esgotar mundo em 20 capítulos'},
 'system':{'name':'Observador do Limiar','personality':'contido, irônico em momentos raros, jamais substitui protagonista','knowledge':'sabe regras da interface e da habilidade; não revela automaticamente verdades sobre deuses e o mundo','appearance':'painel apenas na seleção ou em ocasião dramaticamente significativa','privacy':'nunca revela automaticamente ao mundo a origem do viajante'}
}
(ROOT/'data/worldpack_v2.json').write_text(json.dumps(pack,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('created', len(additional),'additional',len(seed['entities']),'base; clocks',len(clocks))
