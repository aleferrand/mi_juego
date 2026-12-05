"""Traduccion del texto del juego al espanol, en el momento de DIBUJAR.

El juego (y sus pruebas) sigue trabajando con los textos originales; solo lo que se dibuja pasa por
`traducir()`. Asi no se toca ninguna regla: para cambiar o agregar un idioma alcanza con este archivo.

Como agregar un texto nuevo:
  - un texto fijo      -> una linea en FRASES   ("texto original": "traduccion")
  - un texto con datos -> un patron en PATRONES (los (.+) y (\\d+) se pasan a {0}, {1}...)
  - el nombre de un enemigo u objeto -> NOMBRES
"""
import os
import re

REGISTRO = set()          # con TEXTOS_DEBUG=1 anota todo lo que se muestra (para encontrar lo que falta)
_cache = {}

# ----------------------------------------------------------------------------- nombres
NOMBRES = {
    "Orc war party": "Banda de guerra orca", "Orc warrior": "Guerrero orco", "Orc assassin": "Orco asesino",
    "Orc archer": "Arquero orco", "Orc shaman": "Chamán orco", "Orc squire": "Escudero orco",
    "Bog wolf": "Lobo del pantano", "Skeleton": "Esqueleto", "Troll": "Trol",
    "Pocion grande": "Poción grande", "Pocion": "Poción", "Cristal de vision": "Cristal de visión",
    "Bendicion": "Bendición",
}

# ----------------------------------------------------------------------------- textos fijos
FRASES = {
    # --- la historia
    "Zalzur reads an ancient tome in his Ivory Tower when loud explosions echo from far away. On the horizon, Artonia burns. He grabs his staff and a few potions.":
        "Zalzur lee un antiguo tomo en su Torre de Marfil cuando unas fuertes explosiones resuenan a lo lejos. En el horizonte, Artonia arde. Toma su bastón y unas cuantas pociones.",
    "Grab the staff and supplies and set out at once": "Tomar el bastón y las provisiones y partir de inmediato",
    "Scry the city with a spell first": "Observar primero la ciudad con un hechizo",
    "The scrying pool shows a siege army already pulling back from the city. The vision leaves a small crystal behind.":
        "El estanque de visión muestra a un ejército sitiador que ya se retira de la ciudad. La visión deja tras de sí un pequeño cristal.",
    "Hurry to Artonia": "Apresurarse hacia Artonia",
    "Zalzur arrives too late. The attacking army has retreated, leaving only a few enemies behind in the ruined city. Orc warriors are attacking the guards and villagers.":
        "Zalzur llega demasiado tarde. El ejército atacante se ha retirado y solo ha dejado a unos pocos enemigos en la ciudad en ruinas. Unos guerreros orcos atacan a los guardias y a los aldeanos.",
    "Rush in to help": "Correr a ayudar",
    "Zalzur fights the remaining Orcs beside the surviving guards and villagers.":
        "Zalzur lucha contra los orcos que quedan, junto a los guardias y aldeanos sobrevivientes.",
    "Catch your breath": "Recuperar el aliento",
    "The fires die down. The survivors thank Zalzur and explain: the Orc warlord Broot has broken the peace treaty and razes settlement after settlement. A villager, Pip, offers to carry Zalzur's supplies.":
        "Los fuegos se apagan. Los sobrevivientes agradecen a Zalzur y le explican: el señor de la guerra orco, Broot, rompió el tratado de paz y arrasa un asentamiento tras otro. Un aldeano, Pip, se ofrece a cargar las provisiones de Zalzur.",
    "I will end his reign of terror": "Acabaré con su reinado de terror",
    "Tell me more about Broot first": "Cuéntenme primero más sobre Broot",
    "Impressed by Zalzur's courage, the guard Dorn offers to join the journey.":
        "Impresionado por el valor de Zalzur, el guardia Dorn se ofrece a unirse al viaje.",
    "Accept Dorn's offer": "Aceptar la oferta de Dorn",
    "Decline politely": "Rechazar con cortesía",
    "Dorn salutes. 'My shield is yours, wizard.'": "Dorn saluda. «Mi escudo es tuyo, mago.»",
    "Look at the road ahead": "Mirar el camino que sigue",
    "Dorn nods. 'Then watch the roads, wizard. Deserters are loose out there.'":
        "Dorn asiente. «Entonces cuida los caminos, mago. Hay desertores sueltos por ahí.»",
    "Artonia is the first hub. A small shop stands open, and an old road now climbs into the hills, toward where Broot is said to hide.":
        "Artonia es el primer punto de encuentro. Una pequeña tienda está abierta y un viejo camino sube ahora hacia las colinas, donde dicen que se esconde Broot.",
    "Ask the tavern keeper about Broot": "Preguntarle a la tabernera por Broot",
    "Ask the blacksmith about the hills": "Preguntarle al herrero por las colinas",
    "Set out for the hills at once": "Partir hacia las colinas de inmediato",
    "'He hides in a lair under the hills,' whispers the keeper. 'Past the caves, where no map goes.'":
        "«Se esconde en una guarida bajo las colinas», susurra la tabernera. «Más allá de las cuevas, adonde no llega ningún mapa.»",
    "Thank her and set out": "Agradecerle y partir",
    "'The hills are crawling with his scouts,' grunts the blacksmith. 'Keep your staff close.'":
        "«Las colinas están llenas de sus exploradores», gruñe el herrero. «Mantén tu bastón a mano.»",
    "Thank him and set out": "Agradecerle y partir",
    "Through the hills and the caves, Zalzur finds Broot's hidden lair. The warlord sits upon his throne. 'A wizard! Join me, and we will rule these lands together. Refuse, and you die.'":
        "A través de las colinas y las cuevas, Zalzur encuentra la guarida oculta de Broot. El señor de la guerra está sentado en su trono. «¡Un mago! Únete a mí y gobernaremos estas tierras juntos. Si te niegas, morirás.»",
    "Refuse and draw your staff": "Negarte y empuñar tu bastón",
    "Kneel and accept his offer": "Arrodillarte y aceptar su oferta",
    "Broot throws off his cloak and roars. The final battle begins.": "Broot se quita la capa y ruge. Comienza la batalla final.",
    "Spare the surrendering Orcs": "Perdonar a los orcos que se rinden",
    "Show no mercy": "No mostrar piedad",
    "Zalzur kneels. Broot laughs and offers him command of the western army.":
        "Zalzur se arrodilla. Broot ríe y le ofrece el mando del ejército del oeste.",
    "Serve Broot loyally": "Servir a Broot con lealtad",
    "Seize the army when his back is turned": "Tomar el ejército cuando él te dé la espalda",
    "ENDING - A Fragile Peace. Broot falls, the Orcs lay down their arms, and a new treaty is signed in the rebuilt Artonia.":
        "FINAL - Una paz frágil. Broot cae, los orcos deponen las armas y se firma un nuevo tratado en la Artonia reconstruida.",
    "ENDING - The Cost of Victory. Broot is dead, but the war leaves only ashes and a wizard nobody dares to trust.":
        "FINAL - El precio de la victoria. Broot está muerto, pero la guerra solo deja cenizas y un mago en quien nadie se atreve a confiar.",
    "ENDING - The Warlord's Wizard. Zalzur's magic helps Broot conquer the lands.":
        "FINAL - El mago del señor de la guerra. La magia de Zalzur ayuda a Broot a conquistar las tierras.",
    "ENDING - The New Warlord. Zalzur takes the army, and the throne, for himself.":
        "FINAL - El nuevo señor de la guerra. Zalzur toma para sí el ejército y el trono.",
    # --- la escena del ataque a Artonia
    "Zalzur enters the ruined city of Artonia. Buildings burn, the streets are filled with debris, and the survivors desperately try to help the wounded.":
        "Zalzur entra en la ciudad en ruinas de Artonia. Los edificios arden, las calles están llenas de escombros y los sobrevivientes intentan desesperadamente ayudar a los heridos.",
    "In the distance, a group of Orc warriors is attacking a small group of city guards and villagers.":
        "A lo lejos, un grupo de guerreros orcos ataca a un pequeño grupo de guardias de la ciudad y aldeanos.",
    "Hold the line! Do not let them reach the villagers!": "¡Mantengan la línea! ¡No dejen que lleguen a los aldeanos!",
    "For Broot! Crush them all!": "¡Por Broot! ¡Aplástenlos a todos!",
    "Help! Somebody, please help us!": "¡Ayuda! ¡Alguien, por favor, ayúdennos!",
    "They are still fighting... I have to help them!": "Todavía están peleando... ¡tengo que ayudarlos!",
    "A wizard? Kill him!": "¿Un mago? ¡Mátenlo!",
    # --- conversaciones: Lira
    "Halt, wizard. Few people walk this swamp by choice.": "Alto, mago. Pocos caminan por este pantano por gusto.",
    "I'm heading to stop Broot. Care to join me?": "Voy a detener a Broot. ¿Quieres unirte a mí?",
    "Broot burned my village. Why would I trust a wizard?": "Broot quemó mi aldea. ¿Por qué debería confiar en un mago?",
    "Artonia burned too. I saw it myself.": "Artonia también ardió. Lo vi con mis propios ojos.",
    "Then prove it. Bog wolves hunt these reeds.": "Entonces demuéstralo. Lobos del pantano cazan entre estos juncos.",
    "You take the left, I take the right.": "Tú ve por la izquierda, yo voy por la derecha.",
    "Ha! I'm in. Lead the way.": "¡Ja! Cuenta conmigo. Guía el camino.",
    "Wolves are your problem.": "Los lobos son tu problema.",
    "Then we're done here.": "Entonces aquí terminamos.",
    "Watch me fight and judge for yourself.": "Mírame pelear y juzga por ti misma.",
    "Hm. Fair enough. Not today.": "Mm. Justo. Hoy no.",
    "Mind your own business, archer.": "Métete en tus asuntos, arquera.",
    "Then walk on before I loose an arrow.": "Entonces sigue tu camino antes de que suelte una flecha.",
    "Fine. I'm leaving.": "Bien. Me voy.",
    "Smart.": "Sensato.", "Try it.": "Inténtalo.", "Your funeral!": "¡Tú te lo buscaste!",
    # --- Brakk
    "A wizard on my mountain? Speak quickly.": "¿Un mago en mi montaña? Habla rápido.",
    "I need warriors to face Broot.": "Necesito guerreros para enfrentar a Broot.",
    "Broot's orcs took my forge. What can a spellcaster do?": "Los orcos de Broot se llevaron mi forja. ¿Qué puede hacer un hechicero?",
    "I can burn his army to cinders.": "Puedo reducir su ejército a cenizas.",
    "Talk is cheap. Help me clear this rockslide.": "Hablar es barato. Ayúdame a despejar este derrumbe.",
    "Together, then. Spear and spell.": "Juntos, entonces. Lanza y hechizo.",
    "Now that's a plan. I'm with you.": "Eso sí es un plan. Estoy contigo.",
    "Clear it yourself.": "Despéjalo tú mismo.",
    "Hmph. Pass if you can.": "Hmph. Pasa si puedes.",
    "I can pay you well.": "Puedo pagarte bien.",
    "Gold? I'm no mercenary.": "¿Oro? No soy un mercenario.",
    "Out of my way, old man.": "Fuera de mi camino, viejo.",
    "Hah! Bold words for a stick-waver.": "¡Ja! Palabras valientes para un agitador de varitas.",
    "Apologies. I spoke in haste.": "Disculpas. Hablé con prisa.",
    "Hmph. Go on, then.": "Hmph. Sigue, entonces.",
    "Let's settle it, then.": "Arreglémoslo, entonces.",
    "Put up your staff!": "¡Levanta tu bastón!",
    # --- Nyx
    "You're far from home, wizard. Looking for something... or someone?": "Estás lejos de casa, mago. ¿Buscas algo... o a alguien?",
    "Someone who knows the fortress's back ways.": "A alguien que conozca las entradas traseras de la fortaleza.",
    "Maybe I do. What's it worth to you?": "Quizá yo. ¿Cuánto vale para ti?",
    "A fair share of Broot's treasure.": "Una parte justa del tesoro de Broot.",
    "Treasure, hm. Why risk my neck for a wizard?": "Tesoro, mm. ¿Por qué arriesgar el cuello por un mago?",
    "Because Broot's war ruins your trade too.": "Porque la guerra de Broot también arruina tu negocio.",
    "...Fine. You're right. I'm in.": "...Está bien. Tienes razón. Cuenta conmigo.",
    "You shouldn't. Forget it.": "No deberías. Olvídalo.",
    "Then we never met.": "Entonces nunca nos conocimos.",
    "Your freedom. I won't tell the guards.": "Tu libertad. No avisaré a los guardias.",
    "Threats? Wrong crowd.": "¿Amenazas? Mala compañía.",
    "The harbor guard sent me. You're under arrest.": "Me envía la guardia del puerto. Estás arrestado.",
    "Arrest me? Bold. Very bold.": "¿Arrestarme? Audaz. Muy audaz.",
    "Easy now. I'm joking.": "Tranquilo. Estoy bromeando.",
    "Funny. Keep walking.": "Gracioso. Sigue caminando.",
    "I mean it.": "Lo digo en serio.",
    "Then it ends here.": "Entonces termina aquí.",
    # --- el mercader
    "Fine wares, traveler! Potions, herbs, trinkets!": "¡Buena mercadería, viajero! ¡Pociones, hierbas, baratijas!",
    "Show me your best potions.": "Muéstrame tus mejores pociones.",
    "Win my riddle for a discount: what weighs more, a pound of feathers or a pound of iron?":
        "Gana mi acertijo y tendrás descuento: ¿qué pesa más, un kilo de plumas o un kilo de hierro?",
    "They weigh the same.": "Pesan lo mismo.",
    "Sharp mind! Shall I throw in a free herb?": "¡Mente aguda! ¿Te regalo una hierba?",
    "Gladly, thank you.": "Con gusto, gracias.",
    "A pleasure doing business!": "¡Un placer hacer negocios!",
    "Keep it, I'm in a hurry.": "Quédatela, tengo prisa.",
    "Safe travels!": "¡Buen viaje!",
    "The iron, obviously.": "El hierro, obviamente.",
    "Ha! Full price then.": "¡Ja! Entonces, precio completo.",
    "Your prices are robbery.": "Tus precios son un robo.",
    "Robbery?! Out of my sight!": "¡¿Un robo?! ¡Fuera de mi vista!",
    "Calm down, I'm sorry.": "Cálmate, lo siento.",
    "Hmph.": "Hmph.", "Make me.": "Oblígame.", "Guards!": "¡Guardias!",
    # --- el guardian del puente
    "None shall cross the Broken Bridge without answering my riddles.": "Nadie cruzará el Puente Roto sin responder mis acertijos.",
    "I will answer them.": "Los responderé.",
    "I have cities but no houses, forests but no trees, water but no fish. What am I?":
        "Tengo ciudades pero no casas, bosques pero no árboles, agua pero no peces. ¿Qué soy?",
    "A map.": "Un mapa.",
    "Correct. Second: the more you take, the more you leave behind. What am I?":
        "Correcto. Segundo: cuanto más tomas, más dejas atrás. ¿Qué soy?",
    "Footsteps.": "Las huellas.",
    "Correct. The bridge is yours.": "Correcto. El puente es tuyo.",
    "Time.": "El tiempo.", "Wrong again.": "Mal otra vez.", "A dream.": "Un sueño.",
    "Wrong! Begone.": "¡Incorrecto! Largo de aquí.",
    "I will cross by force.": "Cruzaré por la fuerza.",
    "Then you will fall like the others.": "Entonces caerás como los demás.",
    "Stand aside.": "Hazte a un lado.", "So be it.": "Que así sea.",
    "Wait, I'll try the riddles.": "Espera, probaré los acertijos.",
    "Too late.": "Demasiado tarde.",
    "Merchant": "Mercader", "Guardian": "Guardián",
    # --- menu, historia y barras
    "New game": "Nueva partida", "Continue": "Continuar", "Quit": "Salir", "Back": "Volver",
    "Back to main menu": "Volver al menú principal", "Main menu": "Menú principal",
    "Saved games": "Partidas guardadas", "No saved games yet.": "Todavía no hay partidas guardadas.",
    "a fantasy role-playing game": "un juego de rol de fantasía",
    "Algorithms & Data Structures - final project": "Algoritmos y Estructuras de Datos - proyecto final",
    "Read your chronicle": "Leer tu crónica", "Chronicle": "Crónica",
    "[U] Undo": "[U] Deshacer", "[M] Map": "[M] Mapa", "[I] Party & bag": "[I] Equipo y bolsa",
    "[C] Chronicle": "[C] Crónica", "[S] Save": "[S] Guardar", "[Esc] Back": "[Esc] Volver",
    "[Esc] Menu": "[Esc] Menú", "[Enter] Fast travel": "[Enter] Viaje rápido",
    "[M] map  [I] party  [C] chronicle  [P] save  [Esc] menu": "[M] mapa  [I] equipo  [C] crónica  [P] guardar  [Esc] menú",
    "[Space] continue    [Esc] skip": "[Espacio] continuar    [Esc] saltear",
    "[E] Continue the story": "[E] Continuar la historia", "[E] Talk": "[E] Hablar",
    "[E] Answer the riddles": "[E] Responder los acertijos", "[E] Clear the rocks": "[E] Despejar las rocas",
    "You turn back time and return to the previous choice.": "Retrocedes en el tiempo y vuelves a la decisión anterior.",
    "You can only undo in a city or while carrying the Scrying Crystal.":
        "Solo puedes deshacer en una ciudad o llevando el Cristal de visión.",
    "Story event here: stand on the marker and press [E].": "Hay un evento de la historia aquí: párate en el marcador y pulsa [E].",
    "Someone is waiting here: stand on the marker and press [E] to talk.":
        "Alguien te espera aquí: párate en el marcador y pulsa [E] para hablar.",
    "Enemies are patrolling here. Touch one to fight (or avoid them).":
        "Hay enemigos patrullando aquí. Toca a uno para pelear (o evítalos).",
    "An enemy patrols this stretch. Touch it to fight, or sneak past.":
        "Un enemigo patrulla este tramo. Tócalo para pelear, o pasa sin que te vea.",
    "The way is blocked. Go up to it and press [E].": "El paso está bloqueado. Acércate y pulsa [E].",
    "Your bag is full: make room to carry what is inside.": "Tu bolsa está llena: haz lugar para llevar lo que hay adentro.",
    "The merchant sells you a potion.": "El mercader te vende una poción.",
    "The guardian steps aside. The road is open!": "El guardián se aparta. ¡El camino está abierto!",
    "The guardian turns you back.": "El guardián te hace retroceder.",
    "You clear the rockslide off the road.": "Despejas el derrumbe del camino.",
    # --- areas del camino
    "forest": "bosque", "plains": "llanura", "hills": "colinas", "caves": "cuevas", "swamp": "pantano",
    "bridge": "puente", "ambush territory": "territorio de emboscada", "merchant": "mercader",
    "guardian": "guardián", "rockslide": "derrumbe",
    "your decision at the tower": "tu decisión en la torre", "Artonia to be saved": "que Artonia sea salvada",
    # --- mapa
    "World map": "Mapa del mundo", "Route planner": "Planificador de ruta",
    "Click a place to plan the shortest route.": "Haz clic en un lugar para planificar la ruta más corta.",
    "You are already here.": "Ya estás aquí.", "No open road leads there yet.": "Todavía no hay un camino abierto hasta allí.",
    "There is no open road there.": "No hay un camino abierto hasta allí.",
    "green ring: reachable (BFS)": "aro verde: alcanzable (BFS)", "blue: shortest route": "azul: ruta más corta",
    "red dashes: blocked road": "rayas rojas: camino bloqueado", "gold: city   purple: special": "dorado: ciudad   violeta: especial",
    # --- equipo, relaciones, bolsa
    "[1] Party": "[1] Equipo", "[2] Relations": "[2] Relaciones", "[3] Bag": "[3] Bolsa", "Party & bag": "Equipo y bolsa",
    "Arrow A -> B: how A feels about B (-100..100). Not always mutual.":
        "Flecha A -> B: lo que A siente por B (-100..100). No siempre es mutuo.",
    "nobody yet": "nadie todavía", "empty": "vacío", "KEY ITEM": "OBJETO CLAVE",
    "Binary search by name:": "Búsqueda binaria por nombre:", "not found": "no encontrado",
    "Sort: nombre": "Ordenar: nombre", "Sort: tipo": "Ordenar: tipo", "Sort: rareza": "Ordenar: rareza",
    "pocion": "poción", "comun": "común", "epica": "épica", "legendaria": "legendaria",
    "objeto_magico": "objeto mágico", "llave": "llave",
    "decision": "decisión", "reclutamiento": "reclutamiento",
    "SHOP": "TIENDA", "TAVERN": "TABERNA",
    "First line = start of the journey; last line = where you are now. Scroll with the wheel or arrow keys.":
        "La primera línea es el inicio del viaje; la última, dónde estás ahora. Usa la rueda del ratón o las flechas.",
    "enano de la montana, se recluta conversando": "enano de la montaña, se recluta conversando",
    # --- conversacion y combate
    "Affinity": "Afinidad",
    "Battle log": "Registro de batalla", "YOUR TEAM": "TU EQUIPO", "ENEMY": "ENEMIGO",
    "VICTORY!": "¡VICTORIA!", "DEFEAT": "DERROTA", "Try again": "Reintentar", "Your turn.": "Tu turno.",
    "card slot": "ranura de carta", "Turn order (priority queue):": "Orden de turnos (cola de prioridad):",
    "[A] Attack": "[A] Atacar", "[S] Skill": "[S] Habilidad", "[M] Magic": "[M] Magia", "[T] Trap": "[T] Trampa",
    "[E] End turn": "[E] Fin de turno", "[H] Heal": "[H] Curar", "[H] Heal (20 MP)": "[H] Curar (20 de maná)",
    "[W] Wait": "[W] Esperar",
    "Team battle! You move first. Select a fighter, then an action.":
        "¡Batalla por equipos! Mueves primero. Elige un luchador y después una acción.",
    "Attack: choose an enemy.": "Ataque: elige un enemigo.",
    "Special ability: choose an enemy.": "Habilidad especial: elige un enemigo.",
    "Heal: choose an ally.": "Curar: elige un aliado.", "Choose a spell.": "Elige un hechizo.",
    "Choose a trap.": "Elige una trampa.", "Potion: choose an ally to heal.": "Poción: elige a quién curar.",
    "Potion: choose an ally.": "Poción: elige a un aliado.",
    "A trap is set, face down.": "Se coloca una trampa, boca abajo.",
    "attack": "ataque", "charge": "carga", "shadow strike": "golpe sombrío", "thrust": "estocada",
    "arrow rain": "lluvia de flechas", "strike": "golpe", "fire breath": "aliento de fuego", "tail sweep": "coletazo",
}

# ----------------------------------------------------------------------------- textos con datos
_P = lambda rx, plantilla: (re.compile(rx, re.S), plantilla)
PATRONES = [
    # barras
    _P(r"Day (\d+)\s+Party (\d+)/6\s+Endings (\d+)/(\d+)", "Día {0}   Equipo {1}/6   Finales {2}/{3}"),
    _P(r"Objective: (.+) \(1 day\)   next stop: (.+)", "Objetivo: {0} (1 día)   próxima parada: {1}"),
    _P(r"Objective: (.+) \((\d+) days\)   next stop: (.+)", "Objetivo: {0} ({1} días)   próxima parada: {2}"),
    _P(r"(.+) \[blocked\]", "{0} [bloqueado]"),
    _P(r"(.+) > (.+)   \[(\d+)/(\d+)\] (.+)", "{0} > {1}   [{2}/{3}] {4}"),
    _P(r"Blocked: needs (.+?)  \((.+)\)", "Bloqueado: necesitas {0}  ({1})"),
    _P(r"Blocked: needs (.+)", "Bloqueado: necesitas {0}"),
    _P(r"Blocked: (.+)", "Bloqueado: {0}"),
    _P(r"  needs: (.+)", "  requiere: {0}"),
    _P(r"Game saved \(#(\d+)\)\.", "Partida guardada (#{0})."),
    _P(r"You open a chest: (.+)!", "Abres un cofre: {0}."),
    _P(r"You defeated the (.+)\.", "Derrotaste al {0}."),
    _P(r"Ambush! A (.+) jumps out\.", "¡Emboscada! Aparece un {0}."),
    # menu
    _P(r"#(\d+)\s+(\S+ \S+)\s+day (\d+)\s+scene: (.+)", "#{0}  {1}   día {2}   escena: {3}"),
    # mapa
    _P(r"You are in: (.+)   \|   Day (\d+)", "Estás en: {0}   |   Día {1}"),
    _P(r"To: (.+)", "Destino: {0}"),
    _P(r"1 days? of travel", "1 día de viaje"),
    _P(r"(\d+) days of travel", "{0} días de viaje"),
    _P(r"Fast travel: (.+) \((\d+) days\)\.", "Viaje rápido: {0} ({1} días)."),
    _P(r"You have not walked the road (.+) yet\.", "Todavía no recorriste el camino {0}."),
    # equipo, bolsa, cronica
    _P(r"(.+)'s Company   \((\d+)/6\)", "Compañía de {0}   ({1}/6)"),
    _P(r"HP (\d+)   ATK (\d+)   DEF (\d+)   SPD (\d+)   range (\d+)   MP (\d+)",
       "PV {0}   ATQ {1}   DEF {2}   VEL {3}   alcance {4}   maná {5}"),
    _P(r"HP (\d+)   ATK (\d+)   DEF (\d+)   SPD (\d+)   range (\d+)", "PV {0}   ATQ {1}   DEF {2}   VEL {3}   alcance {4}"),
    _P(r"Friends of friends \(BFS from Zalzur\): (.+)", "Amigos de amigos (BFS desde Zalzur): {0}"),
    _P(r"Squire's bag\s+(\d+)/(\d+)\s+sorted by (\w+)", "Bolsa del escudero   {0}/{1}      ordenada por {2}"),
    _P(r"found in slot (\d+)", "encontrado en el casillero {0}"),
    _P(r"heals (\d+)", "cura {0}"),
    _P(r"(\d+) events   \|   endings discovered: (\d+) of (\d+)", "{0} eventos   |   finales descubiertos: {1} de {2}"),
    _P(r"Viaje: (.+) \((\d+) dias\)", "Viaje: {0} ({1} días)"),
    _P(r"Escena: artonia_ataque", "Escena: el ataque a Artonia"),
    _P(r"\w+: abrir_camino", "Se abre un camino"),
    _P(r"\w+: dar_item", "Recibes un objeto"),
    _P(r"\w+: reclutar", "Alguien se suma a tu equipo"),
    _P(r"\w+: afinidad", "Cambia una relación"),
    # conversacion
    _P(r"Conversation with (.+)", "Conversación con {0}"),
    _P(r"(.+) joins your party!", "¡{0} se suma a tu equipo!"),
    _P(r"(.+) turns and walks away\.", "{0} se da la vuelta y se va."),
    _P(r"(.+) lets you pass\.", "{0} te deja pasar."),
    _P(r"(.+) draws a weapon: it's a fight!", "{0} desenvaina: ¡es una pelea!"),
    # combate
    _P(r"A duel begins: (.+) vs (.+)!", "¡Comienza un duelo: {0} contra {1}!"),
    _P(r"(.+) blocks your way! Speed decides who acts\.", "¡{0} te bloquea el paso! La velocidad decide quién actúa."),
    _P(r"(.+) hits (.+) for (\d+) \((.+)\)", "{0} golpea a {1} y causa {2} de daño ({3})"),
    _P(r"(.+) is defeated!", "¡{0} fue derrotado!"),
    _P(r"(.+) heals (.+) \(\+(\d+)\)", "{0} cura a {1} (+{2})"),
    _P(r"A blessing heals the whole team \(\+(\d+)\)", "Una bendición cura a todo el equipo (+{0})"),
    _P(r"(.+) used on (.+) \(\+(\d+)\)", "{0} usado en {1} (+{2})"),
    _P(r"(.+) casts (.+)", "{0} lanza {1}"),
    _P(r"Trap! (.+) springs on (.+)", "¡Trampa! {0} se activa sobre {1}"),
    _P(r"Mirror! (.+) is turned back", "¡Espejo! {0} es devuelta"),
    _P(r"(.+) guards the row", "{0} protege la fila"),
    _P(r"(.+) takes the hit for (.+)", "{0} recibe el golpe por {1}"),
    _P(r"(.+) strikes!", "¡{0} ataca!"),
    _P(r"(.+) breathes over a ROW!", "¡{0} lanza su aliento sobre una FILA!"),
    _P(r"(.+) sweeps a COLUMN!", "¡{0} barre una COLUMNA!"),
    _P(r"(.+) enters phase (\d+): he is furious!", "¡{0} entra en la fase {1}: está furioso!"),
    _P(r"(.+) waits\.", "{0} espera."),
    _P(r"Turn (\d+) - your turn", "Turno {0} - tu turno"),
    _P(r"Turn (\d+) - enemy turn", "Turno {0} - turno enemigo"),
    _P(r"Selected: (.+)", "Seleccionado: {0}"),
    _P(r"(.+) selected\.", "{0} seleccionado."),
    _P(r"Acting now: (.+)", "Actúa ahora: {0}"),
    _P(r"Phase (\d+)", "Fase {0}"),
    _P(r"\[P\] Potion \((\d+)\)", "[P] Poción ({0})"),
]


# ----------------------------------------------------------------------------- el traductor
def traducir(s):
    if not isinstance(s, str) or not s.strip():
        return s
    if os.environ.get("TEXTOS_DEBUG"):
        REGISTRO.add(s)
    if s not in _cache:
        _cache[s] = _traducir(s)
    return _cache[s]


def _traducir(s):
    if "\n" in s:
        return "\n".join(_traducir(linea) for linea in s.split("\n"))
    if s in FRASES:
        return FRASES[s]
    m = re.fullmatch(r"(\s*\d+\.\s+)(.*)", s)                    # botones numerados: "1.  Texto"
    if m:
        return m.group(1) + _traducir(m.group(2))
    for rx, plantilla in PATRONES:
        m = rx.fullmatch(s)
        if m:
            return _nombres(plantilla.format(*[_traducir(g) if g else g for g in m.groups()]))
    return _nombres(s)


def _nombres(s):
    for en, es in NOMBRES.items():
        s = re.sub(rf"\b{re.escape(en)}\b", es, s)
    return s
