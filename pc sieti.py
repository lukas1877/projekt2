import base64
import math
import random
import sqlite3
from contextlib import closing
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import webbrowser


BACKGROUND = "#0b1220"
TEXT = "#e8f0fb"
MUTED = "#91a3bb"
CYAN = "#43d9ff"
GREEN = "#55e6a5"
ORANGE = "#ffb454"
PINK = "#ff6f91"
LIGHT_COLORS = {
	BACKGROUND: "#ffffff", TEXT: "#172638", MUTED: "#46566d",
	CYAN: "#006786", GREEN: "#146342", ORANGE: "#8e4a00", PINK: "#a52850",
	"#132239": "#edf3fa", "#111c2f": "#f6f9fd", "#1c2b42": "#dce8f6",
	"#2b405e": "#c7d9ee", "#24364e": "#bdcde0", "#23314a": "#d8e1ed",
	"#20334a": "#d4dfed", "#263b56": "#a7b8cc", "#1d3048": "#e0eaf7",
}
APP_PATH = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve()
SCOREBOARD_PATH = APP_PATH.with_name("game-scores.sqlite3")


class NetworkAnimation:
	def __init__(self, root):
		self.root = root
		self.running = True
		self.speed = tk.DoubleVar(value=1.0)
		self.theme = tk.StringVar(value="dark")
		self.colors = {}
		self.started_at = time.monotonic()
		self.fact_window = None
		self.fact_label = None
		self.speech_process = None
		self.node_symbol_styles = {}
		self.scoreboard_table = None
		self.fun_facts = [
			"Router nečíta tvoje správy. Pozerá sa hlavne na adresu a hľadá, kadiaľ ich poslať ďalej.",
			"Switch si pamätá, na ktorom porte videl zariadenie. Je to taký vrátnik, ktorý pozná menovky.",
			"DNS je ako telefónny zoznam internetu: názov webu preloží na IP adresu.",
			"Port je ako číslo bytu. IP adresa nájde dom a port konkrétnu aplikáciu v počítači.",
			"Paket má v hlavičke počítadlo skokov. Keď sa minie, router ho zastaví, aby neblúdil donekonečna.",
			"Veľký súbor cestuje po internete rozdelený na veľa malých kúskov. TCP ich na konci poskladá.",
			"Wi-Fi používa rádiové vlny. Steny ich vedia oslabiť, aj keď na ne nevidno.",
			"Pri HTTPS sú dáta zašifrované. Paket teda môže doraziť do cieľa bez toho, aby si ho po ceste niekto prečítal.",
			"Internet nemá jedného hlavného šéfa. Je to obrovská sieť sietí, ktoré spolu komunikujú.",
			"Router zníži TTL pri každom skoku. Nie je to časovač v sekundách, skôr lístok s počtom povolených prestupov.",
		]
		self.main_content = tk.Frame(root, background=BACKGROUND)
		self.main_content.pack(side="left", fill="both", expand=True)
		self.canvas = tk.Canvas(self.main_content, background=BACKGROUND, highlightthickness=0)
		self.canvas.pack(fill="both", expand=True, padx=18)
		self.canvas.bind("<Configure>", self.draw_scene)

		self.nodes = [
			("Internet", "SIEŤ SIETÍ", "NET", CYAN, 0.11, 0.20),
			("Router", "PREPÁJA SIETE", "FW", ORANGE, 0.37, 0.20),
			("Prepínač", "SPÁJA ZARIADENIA", "SW", GREEN, 0.62, 0.48),
			("Server", "POSKYTUJE DÁTA", "SRV", PINK, 0.88, 0.20),
			("Wi-Fi bod", "PRIPÁJA MOBIL", "AP", CYAN, 0.88, 0.60),
			("Počítač", "PRIPOJENÝ KÁBLOM", "PC", GREEN, 0.37, 0.81),
			("Notebook", "PRIPOJENÝ KÁBLOM", "NB", ORANGE, 0.63, 0.83),
			("Tlačiareň", "TLAČÍ CEZ SIEŤ", "PRN", PINK, 0.12, 0.70),
			("Mobil", "PRIPOJENÝ CEZ WI-FI", "MOB", CYAN, 0.88, 0.91),
		]
		self.edges = [
			(0, 1, CYAN, False),
			(1, 2, ORANGE, False),
			(2, 3, GREEN, False),
			(2, 4, CYAN, False),
			(2, 5, GREEN, False),
			(2, 6, ORANGE, False),
			(2, 7, PINK, False),
			(4, 8, CYAN, True),
		]

		self._build_header()
		self._build_packet_summary()
		self._build_footer()
		self._build_packet_panel()
		self.draw_scene()
		self.animate()

	def _build_header(self):
		header = tk.Frame(self.main_content, background=BACKGROUND)
		header.pack(fill="x", before=self.canvas, padx=26, pady=(18, 8))
		title_block = tk.Frame(header, background=BACKGROUND)
		title_block.pack(anchor="w")
		title_text = tk.Frame(title_block, background=BACKGROUND)
		title_text.pack(side="left")
		tk.Label(
			title_block, text="POČÍTAČOVÁ SIEŤ",
			font=("Segoe UI", 18, "bold"), foreground=TEXT, background=BACKGROUND,
		).pack(in_=title_text, anchor="w")
		tk.Label(
			title_block, text="Sieť spája zariadenia, aby si mohli posielať údaje.",
			font=("Segoe UI", 10), foreground=MUTED, background=BACKGROUND,
		).pack(in_=title_text, anchor="w", pady=(2, 0))
		self.mascot = tk.Canvas(
			title_block, width=48, height=52, background=BACKGROUND,
			highlightthickness=0, cursor="hand2",
		)
		self.mascot.pack(side="left", padx=(14, 0))
		self._draw_mascot()
		self.mascot.bind("<Button-1>", self.tell_fun_fact)
		self.mascot.bind("<Enter>", lambda _event: self.mascot.configure(cursor="hand2"))

		tk.Button(title_block, text="Knihy", command=self.show_book_recommendations).pack(
			side="left", padx=(12, 0),
		)

		tk.Button(title_block, text="Videá", command=self.show_videos).pack(
			side="left", padx=(8, 0),
		)

		controls = tk.Frame(header, background=BACKGROUND)
		controls.pack(fill="x", pady=(8, 0))
		tk.Button(
			controls, text="Galéria", command=self.show_scientist_gallery,
		).pack(side="left", padx=(0, 8))
		tk.Button(
			controls, text="Dátové centrá", command=self.show_data_center_gallery,
		).pack(side="left", padx=(0, 8))
		tk.Button(
			controls, text="Pexeso", command=self.show_memory_game,
		).pack(side="left", padx=(0, 8))
		tk.Button(
			controls, text="Kvíz", command=self.show_quiz,
		).pack(side="left", padx=(0, 8))
		tk.Button(
			controls, text="Nájdi klamstvo", command=self.show_lie_game,
		).pack(side="left", padx=(0, 8))
		tk.Button(
			controls, text="Výsledky", command=self.show_scoreboard,
		).pack(side="left", padx=(0, 8))
		tk.Button(
			controls, text="Podrobnosti", command=self.show_explanation,
		).pack(side="left", padx=(0, 8))
		animation_controls = tk.Frame(header, background=BACKGROUND)
		animation_controls.pack(fill="x", pady=(6, 0))
		self.pause_button = tk.Button(
			animation_controls, text="Pozastaviť", command=self.toggle_animation,
			font=("Segoe UI", 9, "bold"), foreground=TEXT, background="#1c2b42",
			activebackground="#2b405e", activeforeground=TEXT, relief="flat",
			padx=12, pady=7, cursor="hand2",
		)
		self.pause_button.pack(side="left", padx=(0, 12))
		tk.Label(
			animation_controls, text="Rýchlosť animácie", font=("Segoe UI", 10),
			foreground=MUTED, background=BACKGROUND,
		).pack(side="left", padx=(0, 6))
		tk.Scale(
			animation_controls, from_=0.25, to=2.5, resolution=0.05, orient="horizontal",
			variable=self.speed, length=110, showvalue=False, sliderlength=16,
			background=BACKGROUND, troughcolor="#24364e", activebackground=CYAN,
			highlightthickness=0, bd=0,
		).pack(side="left")

	def _build_packet_summary(self):
		summary = tk.Frame(self.main_content, background="#132239", padx=12, pady=8)
		summary.pack(fill="x", before=self.canvas, padx=26, pady=(0, 4))
		tk.Label(
			summary, text="Z čoho sa skladá paket?", font=("Segoe UI", 12, "bold"),
			foreground=CYAN, background="#132239",
		).pack(anchor="w")
		parts = tk.Frame(summary, background="#132239")
		parts.pack(fill="x", pady=(4, 0))
		for column, (title, description) in enumerate((
			("Hlavička IP", "Hovorí, odkiaľ paket ide a kam má doraziť."),
			("Hlavička TCP alebo UDP", "Porty určujú, ktorá aplikácia dáta dostane."),
			("Dáta", "Napríklad kúsok obrázka, správy alebo stránky."),
		)):
			part = tk.Frame(parts, background="#132239")
			part.grid(row=0, column=column, sticky="nsew", padx=(0, 8))
			parts.columnconfigure(column, weight=1, uniform="packet_part")
			tk.Label(
				part, text=title, font=("Segoe UI", 10, "bold"),
				foreground=TEXT, background="#132239",
			).pack(anchor="w")
			tk.Label(
				part, text=description, font=("Segoe UI", 10), wraplength=190,
				foreground=TEXT, background="#132239", justify="left",
			).pack(anchor="w")

	def _draw_mascot(self):
		self.mascot.create_oval(17, 3, 31, 17, fill=ORANGE, outline=TEXT, width=1)
		self.mascot.create_oval(21, 8, 23, 10, fill=BACKGROUND, outline="")
		self.mascot.create_oval(26, 8, 28, 10, fill=BACKGROUND, outline="")
		self.mascot.create_arc(
			21, 9, 28, 15, start=205, extent=130, style="arc", outline=BACKGROUND, width=1,
		)
		self.mascot.create_line(24, 18, 24, 34, fill=CYAN, width=4, capstyle=tk.ROUND)
		self.mascot.create_line(24, 22, 14, 29, fill=CYAN, width=3, capstyle=tk.ROUND)
		self.mascot.create_line(24, 22, 34, 29, fill=CYAN, width=3, capstyle=tk.ROUND)
		self.mascot.create_line(24, 33, 17, 42, fill=GREEN, width=3, capstyle=tk.ROUND)
		self.mascot.create_line(24, 33, 31, 42, fill=GREEN, width=3, capstyle=tk.ROUND)
		self.mascot.create_text(24, 49, text="FAKT", fill=MUTED, font=("Segoe UI", 6, "bold"))

	def tell_fun_fact(self, _event=None):
		fact = random.choice(self.fun_facts)
		if self.fact_window is None or not self.fact_window.winfo_exists():
			self.fact_window = tk.Toplevel(self.root)
			self.fact_window.title("Sieťový panáčik")
			self.fact_window.geometry("380x180")
			self.fact_window.resizable(False, False)
			self.fact_window.configure(background="#132239")
			self.fact_window.transient(self.root)
			tk.Label(
				self.fact_window, text="AHA! SIEŤOVÝ FAKT", font=("Segoe UI", 11, "bold"),
				foreground=CYAN, background="#132239",
			).pack(anchor="w", padx=18, pady=(16, 8))
			self.fact_label = tk.Label(
				self.fact_window, font=("Segoe UI", 10), foreground=TEXT,
				background="#132239", wraplength=340, justify="left", anchor="nw",
			)
			self.fact_label.pack(fill="both", expand=True, padx=18, pady=(0, 10))
			tk_button = tk.Button(
				self.fact_window, text="Paráda!", command=self.fact_window.withdraw,
				font=("Segoe UI", 9, "bold"), foreground=TEXT,
				background="#1c2b42", activeforeground=TEXT,
				activebackground="#2b405e", relief="flat", cursor="hand2",
			)
			tk_button.pack(
				anchor="e", padx=18, pady=(0, 14),
			)
		self.fact_label.configure(text=fact)
		self.fact_window.deiconify()
		self.fact_window.lift()
		self._speak_fact(fact)

	def _speak_fact(self, fact):
		if self.speech_process is not None and self.speech_process.poll() is None:
			self.speech_process.terminate()
		escaped_fact = fact.replace("'", "''")
		script = (
			"Add-Type -AssemblyName System.Speech; "
			"$speaker = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
			"$voice = $speaker.GetInstalledVoices() | Where-Object { $_.VoiceInfo.Culture.Name -like 'sk-*' } | Select-Object -First 1; "
			"if ($voice) { $speaker.SelectVoice($voice.VoiceInfo.Name) }; "
			f"$speaker.Speak('{escaped_fact}'); $speaker.Dispose()"
		)
		encoded_script = base64.b64encode(script.encode("utf-16le")).decode("ascii")
		try:
			self.speech_process = subprocess.Popen(
				["powershell.exe", "-NoProfile", "-EncodedCommand", encoded_script],
				stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
				creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
			)
		except OSError:
			self.speech_process = None

	def show_book_recommendations(self):
		books = (
			(
				"Počítačové systémy a siete", "Peter Švec a kol. · Pre začiatočníkov",
				"Začni kapitolami o sieťach. Učebnica sa venuje aj počítačovým systémom a virtualizácii.",
				"Otvoriť PDF", "https://portal.ccvapp.upjs.sk/uploads/videos/nip-pss.pdf",
			),
			(
				"Cloudové počítanie", "Martin Bobák · Dátové centrá a cloud",
				"Začni kapitolou o tom, prečo sa oplatí sústrediť servery do dátových centier. Ďalšie kapitoly vysvetľujú virtuálne stroje, kontajnery a virtuálne siete.",
				"Otvoriť PDF", "https://www.stuba.sk/buxus/docs/stu/pracoviska/vydavatelstvo/DOI__literatura/Bobak_M._-_CLOUDOVE_POCITANIE.pdf",
			),
			(
				"Smerovanie v sieťach poskytovateľov služieb – topologicky orientované smerovacie protokoly",
				"Pavel Segeč, Peter Palúch, Martin Kontšek a Marek Moravčík · Pre pokročilých",
				"Ak už poznáš IP adresy a smerovanie, v tejto učebnici nájdeš podrobný výklad protokolov OSPF a IS-IS.",
				"Stránka vydavateľa", "https://edis.uniza.sk/produkt/7270/Smerovanie-v-sietach-poskytovatelov-sluzieb---topologicky-orientovane-smerovacie-protokoly/",
			),
		)
		self._show_resource_list("Knihy o sieťach a dátových centrách", books)

	def show_videos(self):
		videos = (
			(
				"Úvod do počítačových sietí", "UPJŠ · Slovensky",
				"Čo tvorí internet, ako putujú dáta a prečo zariadenia potrebujú sieťové protokoly.",
				"Prehrať na YouTube", "https://www.youtube.com/watch?v=PG1k8oKYNeo",
			),
			(
				"Ako zistiť svoju IP adresu", "Slovensky",
				"Video sa otvorí na časti, ktorá ukazuje, ako zistiť vlastnú IP adresu.",
				"Prehrať na YouTube", "https://www.youtube.com/watch?v=WxS_NcaMmII&t=600s",
			),
			(
				"360° prehliadka dátového centra", "Google Cloud · Anglicky",
				"Pozri sa do dátového centra v The Dalles v Oregone. Počas prehrávania môžeš meniť smer pohľadu myšou.",
				"Prehrať na YouTube", "https://www.youtube.com/watch?v=zDAYZU4A3w0",
			),
		)
		self._show_resource_list("Videá o sieťach a dátových centrách", videos)

	def _show_resource_list(self, heading, resources):
		window = tk.Toplevel(self.root)
		window.title(heading)
		window.geometry("740x530")
		window.minsize(680, 530)
		window.configure(background=BACKGROUND)
		window.transient(self.root)
		tk.Label(
			window, text=heading, font=("Segoe UI", 17, "bold"),
			foreground=TEXT, background=BACKGROUND,
		).pack(anchor="w", padx=24, pady=(18, 12))
		for title, details, description, link_label, url in resources:
			card_color = "#132239"
			card = tk.Frame(window, background=card_color, padx=12, pady=8)
			card.pack(fill="x", padx=24, pady=(0, 8))
			tk.Label(
				card, text=title, font=("Segoe UI", 11, "bold"),
				foreground=TEXT, background=card_color, wraplength=590, justify="left",
			).pack(anchor="w")
			tk.Label(
				card, text=details, font=("Segoe UI", 9),
				foreground=CYAN, background=card_color,
			).pack(anchor="w")
			tk.Label(
				card, text=description, font=("Segoe UI", 10), foreground=TEXT,
				background=card_color, wraplength=590, justify="left",
			).pack(anchor="w", pady=(4, 5))
			tk.Button(card, text=link_label, command=lambda url=url: webbrowser.open(url)).pack(anchor="w")

	def show_data_center_gallery(self):
		google_gallery = "https://www.datacenters.google/discover-more/photo-gallery/"
		photos = (
			(
				"fairwater-wisconsin.png", "Microsoft Fairwater · Wisconsin, USA",
				"Areál v Mount Pleasant. Microsoft odhaduje výdavky na výstavbu dátových centier vo Wisconsine v rokoch 2024 až 2028 na 4,7 mld. USD.",
				"https://news.microsoft.com/source/2026/06/23/microsoft-completes-construction-on-first-datacenter-facility-in-mount-pleasant-wisconsin/",
			),
			(
				"fairwater-atlanta.png", "Microsoft Fairwater · Atlanta, USA",
				"Serverové skrine s výkonnými grafickými čipmi. Centrum je súčasťou prepojenej infraštruktúry Microsoftu na tréning AI.",
				"https://news.microsoft.com/source/features/ai/from-wisconsin-to-atlanta-microsoft-connects-datacenters-to-build-its-first-ai-superfactory",
			),
			(
				"council-bluffs-interior.png", "Google Council Bluffs · Iowa, USA",
				"Pohľad do vnútra dátového centra. Google uvádza, že od začiatku výstavby v Council Bluffs investoval v Iowe vyše 20 mld. USD.",
				"https://www.datacenters.google/locations/iowa/",
			),
			(
				"council-bluffs-network.png", "Google Council Bluffs · Sieťová sála",
				"V tejto sále smerovače a prepínače umožňujú komunikáciu medzi dátovými centrami Googlu.",
				google_gallery,
			),
			(
				"sines.png", "Start Campus · Sines, Portugalsko",
				"Projekt SINES má plánovanú kapacitu 1,2 GW a odhadované stavebné investície vyše 8,5 mld. EUR. SIN01 je jeho prvá prevádzkovaná budova.",
				"https://www.startcampus.pt/start-campus-inaugurates-sin01-data-center",
			),
		)
		assets = Path(__file__).resolve().parent / "assets" / "data-centers"
		window = tk.Toplevel(self.root)
		window.title("Veľké dátové centrá")
		window.geometry("800x635")
		window.minsize(760, 600)
		window.configure(background=BACKGROUND)
		window.transient(self.root)

		title = tk.Label(window, font=("Segoe UI", 17, "bold"), foreground=TEXT, background=BACKGROUND)
		title.pack(pady=(16, 5))
		caption = tk.Label(
			window, font=("Segoe UI", 10), foreground=TEXT, background=BACKGROUND,
			wraplength=700, justify="center",
		)
		caption.pack(side="bottom", pady=(0, 10))
		controls = tk.Frame(window, background=BACKGROUND)
		controls.pack(side="bottom", fill="x", padx=24, pady=(0, 10))
		picture = tk.Label(window, foreground=MUTED, background="#132239")
		picture.pack(fill="both", expand=True, padx=18, pady=(6, 10))

		index = 0
		tk.Button(controls, text="Predchádzajúca", command=lambda: move(-1)).pack(side="left")
		tk.Button(controls, text="Ďalšia", command=lambda: move(1)).pack(side="right")
		source = tk.Button(controls, text="Zdroj", command=lambda: webbrowser.open(photos[index][3]))
		source.pack(side="right", padx=8)
		position = tk.Label(controls, foreground=CYAN, background=BACKGROUND)
		position.pack(expand=True)

		def move(offset):
			nonlocal index
			index = (index + offset) % len(photos)
			filename, name, description, _url = photos[index]
			title.configure(text=name)
			caption.configure(text=description)
			position.configure(text=f"{index + 1} / {len(photos)}")
			try:
				photo = tk.PhotoImage(master=window, file=str(assets / filename))
			except tk.TclError:
				picture.configure(image="", text="Fotografia nie je dostupná. Otvor zdroj.")
				picture.image = None
			else:
				picture.configure(image=photo, text="")
				picture.image = photo

		window.bind("<Left>", lambda _event: move(-1))
		window.bind("<Right>", lambda _event: move(1))
		move(0)

	def show_scientist_gallery(self):
		people = [
			(
				"Vint Cerf", "1943–", "vint-cerf-card.png",
				"Spolu s Bobom Kahnom vytvoril TCP/IP, protokoly, vďaka ktorým môžu rôzne siete komunikovať ako jeden internet.",
				"Veni Markovski · CC BY 3.0",
				"https://commons.wikimedia.org/wiki/File:Vint_Cerf_-_2010.jpg",
			),
			(
				"Radia Perlman", "1951–", "radia-perlman-card.png",
				"Navrhla Spanning Tree Protocol (STP), ktorý pomáha zabrániť slučkám v prepojených ethernetových sieťach. Pracovala aj na smerovacích protokoloch.",
				"Scientist-100 · CC0",
				"https://commons.wikimedia.org/wiki/File:Radia_Perlman_(2009).jpg",
			),
			(
				"Leonard Kleinrock", "1934–", "leonard-kleinrock-card.png",
				"Jeho výskum paketového prepínania pomohol položiť teoretické základy ARPANETu. V roku 1969 prebehla z UCLA prvá skúšobná správa cez ARPANET.",
				"TippyZora · CC BY-SA 4.0",
				"https://commons.wikimedia.org/wiki/File:Kleinrock_headshot.png",
			),
			(
				"Tim Berners-Lee", "1955–", "tim-berners-lee-card.png",
				"V CERN-e vytvoril World Wide Web: HTML, HTTP, URL a prvý webový server a prehliadač. Web je služba postavená na internete, nie samotný internet.",
				"Enrique Dans · CC BY 2.0",
				"https://commons.wikimedia.org/wiki/File:Tim_Berners-Lee_April_2009.jpg",
			),
			(
				"Elizabeth Feinler", "1931–", "elizabeth-feinler-card.png",
				"Viedla informačné centrum ARPANETu v SRI. Jej tím udržiaval zoznamy počítačov a pomáhal organizovať skoré názvy internetových domén.",
				"Elizabeth Feinler · CC BY-SA 3.0",
				"https://commons.wikimedia.org/wiki/File:ElizabethFeinler-2011.jpg",
			),
		]

		window = tk.Toplevel(self.root)
		window.title("Priekopníci počítačových sietí")
		window.geometry("1120x790")
		window.minsize(780, 620)
		window.configure(background=BACKGROUND)
		window.transient(self.root)

		tk.Label(
			window, text="ĽUDIA, KTORÍ PREPOJILI SVET", font=("Segoe UI", 17, "bold"),
			foreground=TEXT, background=BACKGROUND,
		).pack(anchor="w", padx=24, pady=(20, 3))
		tk.Label(
			window,
			text="Päť priekopníkov, ktorých nápady pomohli vybudovať internet a jeho služby.",
			font=("Segoe UI", 10), foreground=MUTED, background=BACKGROUND,
		).pack(anchor="w", padx=24, pady=(0, 14))

		body = tk.Frame(window, background=BACKGROUND)
		body.pack(fill="both", expand=True, padx=18, pady=(0, 18))
		gallery_canvas = tk.Canvas(body, background=BACKGROUND, highlightthickness=0)
		scrollbar = ttk.Scrollbar(body, orient="vertical", command=gallery_canvas.yview)
		gallery_canvas.configure(yscrollcommand=scrollbar.set)
		scrollbar.pack(side="right", fill="y")
		gallery_canvas.pack(side="left", fill="both", expand=True)
		cards_frame = tk.Frame(gallery_canvas, background=BACKGROUND)
		frame_id = gallery_canvas.create_window((0, 0), window=cards_frame, anchor="nw")
		cards = []
		photo_refs = []
		window.gallery_images = photo_refs
		column_count = 0

		def update_scroll_region(_event=None):
			gallery_canvas.configure(scrollregion=gallery_canvas.bbox("all"))

		def resize_gallery(event):
			nonlocal column_count
			gallery_canvas.itemconfigure(frame_id, width=event.width)
			new_column_count = 3 if event.width >= 1000 else 2 if event.width >= 650 else 1
			if new_column_count == column_count:
				return
			column_count = new_column_count
			for index, card in enumerate(cards):
				card.grid_configure(row=index // column_count, column=index % column_count)
			for column in range(3):
				cards_frame.columnconfigure(column, weight=1 if column < column_count else 0)

		cards_frame.bind("<Configure>", update_scroll_region)
		gallery_canvas.bind("<Configure>", resize_gallery)

		for index, (name, years, image_name, contribution, credit, source_url) in enumerate(people):
			card = tk.Frame(
				cards_frame, background="#132239", highlightbackground="#263b56",
				highlightthickness=1, padx=10, pady=10,
			)
			card.grid(row=index // 3, column=index % 3, sticky="nsew", padx=7, pady=7)
			cards.append(card)
			image_path = Path(__file__).resolve().parent / "assets" / "network-scientists" / image_name
			photo = tk.PhotoImage(file=str(image_path))
			photo_refs.append(photo)
			tk.Label(card, image=photo, background="#101a2b").pack(pady=(0, 10))
			tk.Label(
				card, text=name, font=("Segoe UI", 13, "bold"),
				foreground=TEXT, background="#132239",
			).pack(anchor="w")
			tk.Label(
				card, text=years, font=("Segoe UI", 9),
				foreground=CYAN, background="#132239",
			).pack(anchor="w", pady=(0, 5))
			tk.Label(
				card, text=contribution, font=("Segoe UI", 9),
				foreground=TEXT, background="#132239", wraplength=300,
				justify="left", anchor="w",
			).pack(fill="x", pady=(0, 8))
			credit_label = tk.Label(
				card, text=f"Foto: {credit}", font=("Segoe UI", 7),
				foreground=MUTED, background="#132239", cursor="hand2",
				wraplength=300, justify="left", anchor="w",
			)
			credit_label.pack(anchor="w")
			credit_label.bind(
				"<Button-1>", lambda _event, url=source_url: webbrowser.open(url)
			)


	def _build_footer(self):
		footer = tk.Frame(self.main_content, background=BACKGROUND)
		footer.pack(side="bottom", fill="x", before=self.canvas, padx=26, pady=(2, 16))
		legend = tk.Frame(footer, background=BACKGROUND)
		legend.pack(fill="x")
		tk.Label(
			legend, text="━  Kábel", font=("Segoe UI", 10, "bold"),
			foreground=GREEN, background=BACKGROUND,
		).pack(side="left", padx=(0, 18))
		tk.Label(
			legend, text="┄  Wi-Fi", font=("Segoe UI", 10, "bold"),
			foreground=CYAN, background=BACKGROUND,
		).pack(side="left")
		panel = tk.Frame(footer, background="#132239", padx=14, pady=10)
		panel.pack(fill="x", pady=(6, 0))
		self.packet_demo = tk.Canvas(
			panel, width=278, height=70, background="#132239", highlightthickness=0,
		)
		self.packet_demo.pack(side="right", padx=(12, 0))
		self.packet_demo.create_line(32, 29, 248, 29, fill=CYAN, width=2, arrow=tk.LAST)
		self.demo_packet_label = self.packet_demo.create_text(
			32, 12, text="Paket", fill=CYAN, font=("Segoe UI", 9, "bold"),
		)
		for x, name in ((32, "Počítač"), (104, "Prepínač"), (176, "Router"), (248, "Internet")):
			self.packet_demo.create_oval(x - 5, 24, x + 5, 34, fill="#263b56", outline=CYAN)
			self.packet_demo.create_text(x, 56, text=name, fill=TEXT, font=("Segoe UI", 10))
		self.demo_packet = self.packet_demo.create_rectangle(
			24, 23, 40, 35, fill=CYAN, outline=TEXT, width=2,
		)
		description = tk.Frame(panel, background="#132239")
		description.pack(side="left", fill="x", expand=True)
		tk.Label(
			description, text="Čo sa deje, keď otvoríš web?", font=("Segoe UI", 15, "bold"),
			foreground=CYAN, background="#132239", anchor="w",
		).pack(fill="x")
		tk.Label(
			description,
			text=(
				"Paket je malý balík údajov s adresou cieľa. Sleduj, ako počítač pošle "
				"žiadosť o stránku cez prepínač a router do internetu. "
				"Webový server potom pošle stránku späť v paketoch."
			),
			font=("Segoe UI", 11), foreground=TEXT, background="#132239",
			wraplength=375, justify="left", anchor="w",
		).pack(fill="x", pady=(4, 0))
		practice = tk.Frame(footer, background=BACKGROUND)
		practice.pack(fill="x", pady=(6, 0))
		tk.Label(
			practice, text="Ktoré zariadenie pošle paket z miestnej siete do internetu?",
			font=("Segoe UI", 10, "bold"), foreground=TEXT, background=BACKGROUND,
		).pack(side="left", padx=(0, 8))
		feedback = tk.Label(
			footer, text="Vyber odpoveď a prečítaj si vysvetlenie.",
			font=("Segoe UI", 10), foreground=MUTED, background=BACKGROUND, anchor="w",
		)
		feedback.pack(fill="x", pady=(2, 0))
		for choice, explanation, color in (
			("Prepínač", "Skús znova. Prepínač spája zariadenia v miestnej sieti.", ORANGE),
			("Router", "Správne. Router posiela pakety medzi sieťami podľa adresy cieľa.", GREEN),
		):
			ttk.Button(
				practice, text=choice,
				command=lambda message=explanation, fg=color: feedback.configure(
					text=message, foreground=self.colors.get(fg, fg),
				),
			).pack(side="left", padx=(0, 6))

	def _build_packet_panel(self):
		panel = tk.Frame(self.root, background="#132239", padx=10, pady=10)
		panel.pack(side="right", fill="y", padx=(0, 16), pady=16, before=self.main_content)
		theme_row = tk.Frame(panel, background="#132239")
		theme_row.pack(fill="x", pady=(0, 4))
		for mode, symbol in (("dark", "☾"), ("light", "☀")):
			ttk.Radiobutton(
				theme_row, text=symbol, value=mode, variable=self.theme, command=self._set_theme,
			).pack(side="right", padx=(4, 0))
		tk.Label(
			panel, text="Sprievodca počítačovou sieťou", font=("Segoe UI", 14, "bold"),
			foreground=TEXT, background="#132239", anchor="w",
		).pack(fill="x")
		tk.Label(
			panel, text="Podrobné vysvetlenia zariadení, prenosu, protokolov a ovládania.",
			font=("Segoe UI", 10), foreground=MUTED, background="#132239",
			wraplength=275, justify="left", anchor="w",
		).pack(fill="x", pady=(4, 8))
		guide = ttk.Notebook(panel)
		guide.pack(fill="both", expand=True, pady=(0, 4))
		network_tab = tk.Frame(guide, background="#132239")
		packet_tab = tk.Frame(guide, background="#132239")
		guide.add(network_tab, text="Sieť a ovládanie")
		guide.add(packet_tab, text="Paket po bitoch")
		self._show_sections(network_tab, self._network_sections(), width=35)
		self._show_sections(packet_tab, self._packet_bit_sections(), width=35)

	def _set_theme(self):
		light = self.theme.get() == "light"
		if light == bool(self.colors):
			return
		self.colors = LIGHT_COLORS if light else {}
		changes = LIGHT_COLORS if light else {value: key for key, value in LIGHT_COLORS.items()}
		self._recolor_widgets(self.root, changes)
		self.draw_scene()

	def _recolor_widgets(self, widget, changes):
		options = ("background", "foreground", "activebackground", "activeforeground", "insertbackground", "troughcolor")
		available = widget.keys()
		widget.configure(**{
			option: changes[widget.cget(option)]
			for option in options if option in available and widget.cget(option) in changes
		})
		if isinstance(widget, tk.Canvas) and widget is not self.canvas:
			self._recolor_canvas(widget, changes)
		if isinstance(widget, tk.Text):
			for tag in ("heading", "term", "body"):
				color = widget.tag_cget(tag, "foreground")
				if color in changes:
					widget.tag_configure(tag, foreground=changes[color])
		for child in widget.winfo_children():
			if not isinstance(child, tk.Toplevel):
				self._recolor_widgets(child, changes)

	def _recolor_canvas(self, canvas, changes, tag="all"):
		for item in canvas.find_withtag(tag):
			options = ("fill",) if canvas.type(item) in ("text", "line") else ("fill", "outline")
			for option in options:
				color = canvas.itemcget(item, option)
				if color in changes:
					canvas.itemconfigure(item, **{option: changes[color]})

	def show_explanation(self):
		window = tk.Toplevel(self.root)
		title = "Ako čítať model siete"
		window.title(title)
		window.geometry("700x620")
		window.minsize(540, 420)
		window.configure(background=BACKGROUND)
		window.transient(self.root)

		tk.Label(
			window, text=title, font=("Segoe UI", 17, "bold"),
			foreground=TEXT, background=BACKGROUND,
		).pack(anchor="w", padx=22, pady=(20, 4))
		tk.Label(
			window,
			text="Prehľad zariadení, spojení a animovaného prenosu dát.",
			font=("Segoe UI", 10), foreground=MUTED, background=BACKGROUND,
		).pack(anchor="w", padx=22, pady=(0, 14))

		body = tk.Frame(window, background=BACKGROUND)
		body.pack(fill="both", expand=True, padx=22, pady=(0, 18))
		self._show_sections(body, self._network_sections())

	def _show_sections(self, parent, sections, width=70):
		text = tk.Text(
			parent, width=width, wrap="word", padx=12, pady=12, spacing1=3, spacing3=8,
			background="#111c2f", foreground=TEXT, insertbackground=TEXT,
			font=("Segoe UI", 10), relief="flat", borderwidth=0,
		)
		scrollbar = ttk.Scrollbar(parent, orient="vertical", command=text.yview)
		text.configure(yscrollcommand=scrollbar.set)
		scrollbar.pack(side="right", fill="y")
		text.pack(side="left", fill="both", expand=True)

		text.tag_configure("heading", font=("Segoe UI", 11, "bold"), foreground=CYAN)
		text.tag_configure("term", font=("Segoe UI", 10, "bold"), foreground=ORANGE)
		text.tag_configure("body", foreground=TEXT)

		for heading, entries in sections:
			text.insert("end", heading + "\n", "heading")
			for term, explanation in entries:
				text.insert("end", term + ": ", "term")
				text.insert("end", explanation + "\n", "body")
			text.insert("end", "\n")
		text.configure(state="disabled")

	def _network_sections(self):
		return [
			("Zariadenia v modeli", [
				("Internet", "Vonkajšia sieť, napríklad webové servery a služby mimo domácnosti alebo kancelárie."),
				("Router / firewall", "Prepája miestnu sieť s inými sieťami. Router posiela prevádzku ďalej podľa cieľovej adresy; firewall môže povoľovať alebo blokovať spojenia podľa pravidiel."),
				("Prepínač (switch)", "Hlavný prepínač miestnej siete. Prepája káblové zariadenia a prenáša rámce medzi správnymi portmi."),
				("Server", "Počítač poskytujúci služby alebo dáta ostatným zariadeniam, napríklad súbory, web alebo aplikáciu."),
				("Wi-Fi bod", "Prístupový bod prepája bezdrôtové zariadenia s miestnou sieťou. V tomto modeli je mobil pripojený cez Wi-Fi."),
				("PC a notebook", "Klientske zariadenia, ktoré môžu žiadať dáta od servera alebo ich posielať do siete. V modeli sú pripojené káblom."),
				("Tlačiareň", "Sieťová tlačiareň prijíma tlačové úlohy od počítačov cez miestnu sieť."),
			]),
			("Čo je dátový paket?", [
				("Paket", "V bežnej reči je paket menšia jednotka dát posielaná sieťou. Presný názov závisí od vrstvy: TCP prenáša segmenty, UDP datagramy, IP pakety a Ethernet alebo Wi-Fi rámce."),
				("IP hlavička", "Obsahuje zdrojovú a cieľovú IP adresu a údaj o tom, aký protokol nasleduje. Pole TTL (IPv4) alebo Hop Limit (IPv6) sa pri každom routeri zníži; pri nule sa paket zahodí, aby nekoloval v slučke."),
				("TCP hlavička", "Obsahuje zdrojový a cieľový port, poradové a potvrdzovacie čísla a príznaky spojenia. TCP doručuje usporiadaný prúd dát a opakuje prenos stratených častí."),
				("UDP hlavička", "Je jednoduchšia: uvádza najmä porty a dĺžku. UDP samo nezaručuje doručenie ani poradie, preto sa hodí napríklad na hovory, živé vysielanie alebo DNS."),
				("Porty", "IP adresa určuje zariadenie; port určuje aplikáciu alebo službu v ňom. Napríklad webové servery často používajú port 443 pre HTTPS."),
				("Užitočné dáta", "Payload je obsah prenášaný vo vnútri. Pri HTTPS ho TLS zašifruje, takže zariadenia po ceste zvyčajne vidia adresy a metadáta, nie obsah stránky."),
				("Veľkosť dát", "Veľký súbor sa prenáša v mnohých častiach. TCP ich na príjemnej strane zoradí a poskytne aplikácii súvislé dáta; IP paket sa pri prenose môže meniť alebo rozdeliť podľa vlastností linky."),
			]),
			("Vrstvy a zapuzdrovanie", [
				("Aplikačná vrstva", "HTTP/HTTPS opisuje webové požiadavky a odpovede. DNS prekladá názvy ako example.com na IP adresy. Aplikácia pripraví obsah, ktorý chce poslať."),
				("Transportná vrstva", "TCP alebo UDP pridá porty a svoje riadiace údaje. Porty umožnia doručiť dáta správnej aplikácii na danom počítači."),
				("Internetová vrstva", "IP pridá adresu odosielateľa a príjemcu. Routery podľa cieľovej IP vyberajú ďalší smer; nemusia poznať obsah správy."),
				("Linková vrstva", "Ethernet alebo Wi-Fi zabalí IP paket do rámca pre jeden úsek cesty. Rámec používa MAC adresy zariadení na miestnej linke."),
				("Zapuzdrovanie", "Pri odosielaní sa dáta postupne zabalia: HTTP obsah → TCP segment alebo UDP datagram → IP paket → Ethernet/Wi-Fi rámec → bity po kábli alebo rádiom."),
				("Na routeri", "Router odstráni rámec prijatý na jednom spoji, skontroluje IP paket a vytvorí nový rámec pre ďalší spoj. Zdrojová a cieľová MAC sa preto menia po jednotlivých linkách; cieľová IP zvyčajne zostáva rovnaká až k cieľu."),
				("Rozbalenie", "Prijímacie zariadenie postupuje opačne: kontroluje rámec, IP paket a transportnú hlavičku, potom odovzdá obsah správnej aplikácii."),
			]),
			("Čo sa deje pri otvorení webu?", [
				("1. DNS", "Počítač zistí IP adresu názvu webu. Odpoveď môže mať uloženú v dočasnej cache, takže DNS sa nemusí pýtať pri každom otvorení."),
				("2. Spojenie", "Pre HTTPS prehliadač nadviaže bezpečné spojenie, zvyčajne cez TCP a TLS alebo cez QUIC nad UDP. Vyberie sa aj cieľový port služby."),
				("3. Požiadavka", "Prehliadač pošle HTTP požiadavku. Pri HTTPS je jej obsah zašifrovaný TLS, hoci IP adresy a niektoré informácie potrebné na doručenie zostávajú viditeľné."),
				("4. Cesta", "Switch doručí rámec v miestnej sieti. Ak je cieľ mimo nej, počítač pošle rámec routeru, ktorý paket nasmeruje ďalej cez internet."),
				("5. Odpoveď", "Server vráti odpoveď rovnakými sieťovými vrstvami. TCP na prijímacej strane zoradí časti, prípadne si vyžiada opakovanie stratených dát, a prehliadač zobrazí stránku."),
			]),
			("Služby a zariadenia siete", [
				("Switch a MAC", "Switch sa učí, na ktorom porte videl jednotlivé MAC adresy, a rámce posiela na príslušný port. Nevie však sám smerovať medzi rôznymi IP sieťami, pokiaľ nejde o viacvrstvový switch."),
				("Router a smerovanie", "Router má rozhrania v rôznych sieťach a tabuľku trás. Pre paket vyberie ďalší skok; ak cieľ nie je v miestnej sieti, počítač zvyčajne použije predvolenú bránu."),
				("DHCP", "DHCP automaticky prenajme zariadeniu IP adresu a často mu poskytne aj masku siete, predvolenú bránu a adresu DNS servera."),
				("DNS", "DNS je distribuovaný systém názvov. Prehliadač sa pýta resolvera, ktorý môže odpoveď nájsť v cache alebo ju získať od ďalších DNS serverov."),
				("NAT", "Router s NAT prekladá súkromné adresy zariadení na verejnú adresu, často aj s číslami portov. Vďaka tomu môže viac zariadení zdieľať jedno internetové pripojenie."),
				("Firewall", "Firewall porovnáva spojenia s pravidlami. Môže kontrolovať adresy, porty, protokoly a stav spojenia; povolenie jednej komunikácie automaticky neznamená povolenie všetkej ostatnej."),
			]),
			("Ako funguje animácia", [
				("Pulzujúce body", "Sú iba symboly paketov. Pohybujú sa po linkách, aby bolo vidieť cestu dát; nejde o skutočné pakety zachytené v počítači."),
				("Spojenia", "Plná čiara znázorňuje káblové spojenie a čiarkovaná čiara Wi-Fi. Farby pomáhajú rozlíšiť jednotlivé vetvy siete."),
				("Ovládanie", "Tlačidlo Pozastaviť zastaví pohyb bodov. Posuvník Rýchlosť mení rýchlosť animácie, nie skutočnú prenosovú rýchlosť siete."),
			]),
			("Čo model nesimuluje", [
				("Zjednodušenie", "Body sa pohybujú jedným smerom a po dosiahnutí konca sa vrátia na začiatok. To je len vizuálna pomôcka; skutočná komunikácia býva obojsmerná."),
				("Nie je to monitor siete", "Model nečíta sieťovú prevádzku a neukazuje skutočný počet paketov, ich obsah, oneskorenie, stratu, šifrovanie ani vyťaženie spojenia."),
			]),
		]

	def _packet_bit_sections(self):
		return (
			("1. Ako do seba vrstvy zapadajú", (
				("Bit", "Jedna číslica 0 alebo 1. Napríklad 01000001 je 8 bitov a v kódovaní UTF-8 predstavuje písmeno A."),
				("Aplikačné dáta", "Obsah pre aplikáciu, napríklad časť stránky. Dĺžka a význam bitov závisia od použitého formátu. Pri HTTPS prenáša TCP napríklad šifrované dáta TLS."),
				("Poradie v rámci", "Hlavička Ethernetu → hlavička IP → hlavička TCP alebo UDP → aplikačné dáta → prípadná výplň Ethernetu → FCS."),
			)),
			("2. Ethernet II bez VLAN", (
				("Pred rámcom • 56 + 8 bitov", "Preambula pomáha so synchronizáciou a oddeľovač SFD označuje začiatok rámca."),
				("Cieľová MAC • 48 bitov", "Adresa príjemcu na miestnom spoji."),
				("Zdrojová MAC • 48 bitov", "Adresa odosielateľa na miestnom spoji."),
				("EtherType • 16 bitov", "Určuje obsah rámca. Hodnota 0x0800 označuje IPv4 a 0x86DD označuje IPv6."),
				("Dáta a výplň • 368 až 12 000 bitov", "Tu je napríklad IP paket. Krátke dáta sa doplnia na aspoň 46 bajtov."),
				("FCS • 32 bitov", "Kontrolná hodnota CRC-32 na odhalenie chýb pri prenose rámca."),
			)),
			("3. IPv4 paket", (
				("Verzia • 4 bity", "Pre IPv4 má hodnotu 0100."),
				("IHL • 4 bity", "Dĺžka hlavičky v 32-bitových slovách. Hodnota 0101 znamená 20 bajtov."),
				("DSCP • 6 bitov a ECN • 2 bity", "DSCP označuje spôsob zaobchádzania s paketom. ECN môže signalizovať preťaženie siete."),
				("Celková dĺžka • 16 bitov", "Počet bajtov celého IP paketu aj s hlavičkou."),
				("Identifikácia • 16 bitov", "Pomáha spojiť časti jedného rozdeleného paketu."),
				("Príznaky • 3 bity", "Rezervovaný bit je 0. DF zakazuje delenie a MF označuje, že nasledujú ďalšie časti."),
				("Posun fragmentu • 13 bitov", "Poloha časti v pôvodných dátach v jednotkách po 8 bajtov."),
				("TTL • 8 bitov", "Router hodnotu pri preposielaní zníži. Po vyčerpaní sa paket zahodí."),
				("Protokol • 8 bitov", "Určuje, čo nasleduje po hlavičke. TCP má číslo 6 a UDP číslo 17."),
				("Kontrolný súčet • 16 bitov", "Chráni hlavičku IPv4 pred chybami."),
				("Zdrojová a cieľová IPv4 adresa • po 32 bitov", "Určujú odosielateľa a príjemcu."),
				("Voľby a výplň • 0 až 320 bitov", "Voliteľné údaje. S nimi má hlavička 20 až 60 bajtov. Za hlavičkou nasleduje obsah paketu."),
			)),
			("4. IPv6 paket", (
				("Verzia • 4 bity", "Pre IPv6 má hodnotu 0110."),
				("Trieda prenosu • 8 bitov", "Obsahuje DSCP (6 bitov) a ECN (2 bity)."),
				("Značka toku • 20 bitov", "Označuje pakety patriace k rovnakému toku."),
				("Dĺžka obsahu • 16 bitov", "Počet bajtov za základnou hlavičkou vrátane rozširujúcich hlavičiek."),
				("Nasledujúca hlavička • 8 bitov", "Označuje rozširujúcu hlavičku alebo protokol ako TCP či UDP."),
				("Limit skokov • 8 bitov", "Pri každom preposlaní cez router sa zníži o jeden."),
				("Zdrojová a cieľová IPv6 adresa • po 128 bitov", "Základná hlavička spolu zaberá 320 bitov, teda 40 bajtov."),
			)),
			("5. TCP segment", (
				("Zdrojový a cieľový port • po 16 bitov", "Označujú konce spojenia v aplikáciách. Webový server pri HTTPS bežne používa port 443."),
				("Poradové číslo • 32 bitov", "Pomáha zoradiť bajty prenášaných dát. Pri otvorení spojenia prenáša počiatočné číslo."),
				("Potvrdzovacie číslo • 32 bitov", "Pri nastavenom ACK označuje poradové číslo ďalšieho očakávaného bajtu."),
				("Data Offset • 4 bity", "Dĺžka TCP hlavičky v 32-bitových slovách."),
				("Rezervované bity a príznaky • 12 bitov", "Základný formát má 4 rezervované bity a 8 príznakov po 1 bite. AccECN využíva jeden rezervovaný bit ako príznak AE."),
				("Príznaky TCP • každý 1 bit", "CWR a ECE súvisia s preťažením, URG označuje platný ukazovateľ naliehavých dát, ACK platné potvrdenie, PSH pokyn odovzdať dáta aplikácii, RST zrušenie spojenia, SYN jeho nadviazanie a FIN koniec odosielania."),
				("Okno • 16 bitov", "Prijímač oznamuje, koľko ďalších dát môže prijať."),
				("Kontrolný súčet • 16 bitov", "Pomáha odhaliť chyby v hlavičke a dátach TCP."),
				("Ukazovateľ naliehavých dát • 16 bitov", "Má význam pri nastavenom príznaku URG."),
				("Voľby a výplň • 0 až 320 bitov", "Hlavička spolu meria 20 až 60 bajtov. Za ňou môžu nasledovať aplikačné dáta."),
			)),
			("6. UDP datagram", (
				("Zdrojový a cieľový port • po 16 bitov", "Označujú aplikácie na oboch koncoch prenosu."),
				("Dĺžka • 16 bitov", "Počet bajtov UDP hlavičky aj jej dát."),
				("Kontrolný súčet • 16 bitov", "Pomáha odhaliť chyby. Hlavička UDP má spolu 64 bitov, teda 8 bajtov. Za ňou nasledujú dáta."),
			)),
			("7. Príklad výpočtu", (
				("IPv4 + TCP + 16 bajtov dát", "Bez volieb je to 20 + 20 + 16 = 56 bajtov IP paketu, teda 448 bitov."),
				("Ten istý paket na Ethernete", "Pridaj 14 bajtov ethernetovej hlavičky a 4 bajty FCS. Rámec má 74 bajtov, teda 592 bitov. Pred ním sa odošle ešte 8 bajtov preambuly a SFD."),
			)),
		)

	def _open_scoreboard_database(self):
		connection = sqlite3.connect(SCOREBOARD_PATH)
		try:
			connection.execute("""
				CREATE TABLE IF NOT EXISTS results (
					id INTEGER PRIMARY KEY,
					game TEXT NOT NULL,
					score INTEGER NOT NULL,
					total INTEGER NOT NULL,
					attempts INTEGER
				)
			""")
		except sqlite3.Error:
			connection.close()
			raise
		return connection

	def _save_game_result(self, game, score, total, attempts=None):
		try:
			with closing(self._open_scoreboard_database()) as connection, connection:
				connection.execute(
					"INSERT INTO results (game, score, total, attempts) VALUES (?, ?, ?, ?)",
					(game, score, total, attempts),
				)
		except sqlite3.Error:
			return " Výsledok sa nepodarilo uložiť."
		if self.scoreboard_table is not None and self.scoreboard_table.winfo_exists():
			self._refresh_scoreboard()
		return ""

	def _refresh_scoreboard(self):
		table = self.scoreboard_table
		table.delete(*table.get_children())
		try:
			with closing(self._open_scoreboard_database()) as connection:
				results = connection.execute("""
					SELECT game, score, total, attempts FROM results
					ORDER BY game, attempts, CAST(score AS REAL) / total DESC, id DESC
				""").fetchall()
		except sqlite3.Error:
			self.scoreboard_status.configure(text="Výsledky sa nepodarilo načítať.")
			return
		for game, score, total, attempts in results:
			if attempts is None:
				result, detail = f"{score} / {total} správne", ""
			else:
				result = f"Hráč 1: {score}  |  Hráč 2: {total - score}"
				detail = str(attempts)
			table.insert("", "end", values=(game, result, detail))
		self.scoreboard_status.configure(
			text="" if results else "Výsledok sa zobrazí po dokončení prvej hry.",
		)

	def show_scoreboard(self):
		if self.scoreboard_table is not None and self.scoreboard_table.winfo_exists():
			self._refresh_scoreboard()
			self.scoreboard_table.winfo_toplevel().lift()
			return
		window = tk.Toplevel(self.root)
		window.title("Výsledková tabuľka")
		window.geometry("610x400")
		window.minsize(490, 290)
		window.configure(background=BACKGROUND)
		window.transient(self.root)
		tk.Label(
			window, text="Výsledková tabuľka", font=("Segoe UI", 17, "bold"),
			foreground=TEXT, background=BACKGROUND,
		).pack(anchor="w", padx=24, pady=(18, 12))
		frame = tk.Frame(window, background=BACKGROUND)
		frame.pack(fill="both", expand=True, padx=24)
		table = ttk.Treeview(frame, columns=("game", "result", "attempts"), show="headings")
		for column, label, width in (
			("game", "Hra", 150), ("result", "Výsledok", 200), ("attempts", "Pokusy", 85),
		):
			table.heading(column, text=label)
			table.column(column, width=width, minwidth=width, anchor="center")
		self.scoreboard_table = table
		scrollbar = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
		table.configure(yscrollcommand=scrollbar.set)
		scrollbar.pack(side="right", fill="y")
		table.pack(side="left", fill="both", expand=True)
		self.scoreboard_status = tk.Label(window, foreground=MUTED, background=BACKGROUND)
		self.scoreboard_status.pack(anchor="w", padx=24, pady=(6, 10))
		self._refresh_scoreboard()

	def show_lie_game(self):
		rounds = [
			("Router", (
				"Router prepája rôzne siete.",
				"Router používa smerovaciu tabuľku na výber ďalšej cesty.",
				"Router musí prečítať text správy, aby ju mohol smerovať.",
			), 2, "Router sa pri smerovaní riadi cieľovou IP adresou."),
			("Lokálna sieť", (
				"Switch môže prepájať zariadenia v lokálnej sieti.",
				"Switch pri bežnom prepínaní rámcov používa MAC adresy.",
				"Zariadenia v lokálnej sieti spolu komunikujú iba vtedy, keď funguje internet.",
			), 2, "Zariadenia v lokálnej sieti môžu komunikovať aj bez internetu."),
			("Wi-Fi", (
				"Wi-Fi prenáša dáta pomocou rádiových vĺn.",
				"Steny môžu zoslabovať signál Wi-Fi.",
				"Plný počet čiarok signálu vždy znamená, že internet funguje.",
			), 2, "Čiarky ukazujú silu signálu Wi-Fi. Samotné internetové pripojenie môže mať výpadok."),
			("IP paket", (
				"IP hlavička obsahuje cieľovú IP adresu.",
				"Router pri smerovaní paketu IPv4 znižuje hodnotu TTL.",
				"Hodnota TTL sa pri každom prechode routerom zvyšuje.",
			), 2, "TTL pri smerovaní klesá, aby pakety nemohli kolovať donekonečna."),
			("Animácia", (
				"Pohybujúce sa bodky znázorňujú pakety.",
				"Animáciu môžeš pozastaviť tlačidlom.",
				"Posuvník rýchlosti mení rýchlosť tvojho internetového pripojenia.",
			), 2, "Posuvník mení iba rýchlosť animácie."),
		]
		self._show_question_game(rounds, find_lie=True)

	def show_quiz(self):
		questions = [
			("Kto posiela dáta medzi rôznymi sieťami?", (
				"Router", "Tlačiareň", "Wi-Fi anténa v mobile",
			), 0, "Router rozhoduje, kam sa má sieťová prevádzka poslať ďalej."),
			("Čo robí switch v miestnej sieti?", (
				"Prepája zariadenia v lokálnej sieti", "Zrýchľuje internet u operátora", "Ukladá všetky heslá",
			), 0, "Switch prepája zariadenia v LAN a posiela rámce na príslušné porty."),
			("Čo predstavuje pulzujúca bodka v tomto programe?", (
				"Skutočný paket zachytený z internetu", "Vizuálny symbol prenosu dát", "Ukazovateľ Wi-Fi signálu",
			), 1, "Je to len animácia. Program nezachytáva skutočnú sieťovú prevádzku."),
			("Čo zvyčajne nájdeš v hlavičke paketu?", (
				"Adresovacie a riadiace informácie", "Celú obrazovku odosielateľa", "Názov farby kábla",
			), 0, "Hlavička nesie údaje potrebné na doručenie, napríklad adresy a typ protokolu."),
			("Ktorá čiara v modeli označuje Wi-Fi?", (
				"Hrubá oranžová čiara", "Čiarkovaná čiara", "Každá zelená čiara",
			), 1, "Wi-Fi spojenie je zobrazené čiarkovanou čiarou medzi prístupovým bodom a mobilom."),
			("Mení posuvník skutočnú rýchlosť internetu?", (
				"Áno, zrýchli router", "Áno, ale iba Wi-Fi", "Nie, mení iba rýchlosť animácie",
			), 2, "Posuvník ovláda len rýchlosť pohybu bodiek na obrazovke."),
		]
		self._show_question_game(questions)

	def _show_question_game(self, questions, *, find_lie=False):
		def shuffle_questions():
			rounds = random.sample(questions, len(questions))
			if not find_lie:
				return rounds
			shuffled = []
			for topic, choices, correct, explanation in rounds:
				order = random.sample(range(len(choices)), len(choices))
				shuffled.append((
					f"{topic} – ktoré tvrdenie je klamstvo?",
					tuple(choices[i] for i in order), order.index(correct), explanation,
				))
			return shuffled

		rounds = shuffle_questions()
		progress_word = "KOLO" if find_lie else "OTÁZKA"
		question_index = 0
		score = 0
		answered = False
		selected_answer = tk.IntVar(value=-1)
		radio_buttons = []

		window = tk.Toplevel(self.root)
		window.title("2 pravdy a 1 klamstvo" if find_lie else "Sieťový mini-kvíz")
		window.geometry("680x570")
		window.minsize(540, 480)
		window.configure(background=BACKGROUND)
		window.transient(self.root)

		tk.Label(
			window, text="2 PRAVDY A 1 KLAMSTVO" if find_lie else "VÝZVA: SIEŤOVÝ EXPERT",
			font=("Segoe UI", 17, "bold"),
			foreground=TEXT, background=BACKGROUND,
		).pack(anchor="w", padx=24, pady=(22, 3))
		progress_label = tk.Label(
			window, font=("Segoe UI", 9, "bold"), foreground=CYAN,
			background=BACKGROUND,
		)
		progress_label.pack(anchor="w", padx=24, pady=(0, 16))

		question_label = tk.Label(
			window, font=("Segoe UI", 13, "bold"), foreground=TEXT,
			background=BACKGROUND, wraplength=620, justify="left", anchor="w",
		)
		question_label.pack(fill="x", padx=24, pady=(0, 14))
		options_frame = tk.Frame(window, background=BACKGROUND)
		options_frame.pack(fill="both", expand=True, padx=24)
		feedback_label = tk.Label(
			window, text="Vyber odpoveď a over si, čo vieš.",
			font=("Segoe UI", 10), foreground=MUTED, background=BACKGROUND,
			wraplength=490 if find_lie else 620, justify="left", anchor="w",
			height=4 if find_lie else 3,
		)
		feedback_label.pack(fill="x", padx=24, pady=(12, 4))
		action_button = tk.Button(
			window, text="Overiť odpoveď", command=lambda: submit_answer(),
			font=("Segoe UI", 10, "bold"), foreground=BACKGROUND, background=CYAN,
			activebackground="#8cecff", activeforeground=BACKGROUND,
			relief="flat", padx=18, pady=9, cursor="hand2",
		)
		action_button.pack(anchor="e", padx=24, pady=(4, 20))

		def render_question():
			nonlocal answered
			answered = False
			selected_answer.set(-1)
			question, choices, _correct, _explanation = rounds[question_index]
			progress_label.configure(
				text=f"{progress_word} {question_index + 1} / {len(rounds)}     SKÓRE {score}"
			)
			question_label.configure(text=question)
			feedback_label.configure(text="Označ nepravdivé tvrdenie." if find_lie else "Vyber jednu možnosť.",
				foreground=MUTED,)
			for button in radio_buttons:
				button.destroy()
			radio_buttons.clear()
			for choice_index, choice in enumerate(choices):
				button = tk.Radiobutton(
					options_frame, text=choice, variable=selected_answer,
					value=choice_index, indicatoron=False, anchor="w", justify="left",
					wraplength=460 if find_lie else 570, padx=14, pady=9, font=("Segoe UI", 10),
					background="#15243a", foreground=TEXT,
					activebackground="#203651", activeforeground=TEXT,
					selectcolor="#234363", relief="flat", borderwidth=0,
				)
				button.pack(fill="x", pady=4)
				radio_buttons.append(button)
			action_button.configure(text="Overiť odpoveď", command=submit_answer)

		def submit_answer():
			nonlocal answered, score
			if answered:
				advance_question()
				return
			if selected_answer.get() < 0:
				feedback_label.configure(text="Najprv vyber jednu odpoveď!", foreground=ORANGE)
				return
			answered = True
			_question, choices, correct, explanation = rounds[question_index]
			if selected_answer.get() == correct:
				score += 1
				feedback_label.configure(text=f"Správne! {explanation}", foreground=GREEN)
			else:
				answer_label = "Klamstvo" if find_lie else "Nie celkom. Správne"
				feedback_label.configure(
					text=f"{answer_label}: {choices[correct].rstrip('.')}. {explanation}",
					foreground=ORANGE,
				)
			if question_index == len(rounds) - 1:
				game = "Nájdi klamstvo" if find_lie else "Kvíz"
				save_error = self._save_game_result(game, score, len(rounds))
				if save_error:
					feedback_label.configure(text=feedback_label.cget("text") + save_error)
			for button in radio_buttons:
				button.configure(state="disabled")
			progress_label.configure(
				text=f"{progress_word} {question_index + 1} / {len(rounds)}     SKÓRE {score}"
			)
			next_label = "Ďalšie kolo" if find_lie else "Ďalšia otázka"
			if find_lie and question_index == len(rounds) - 1:
				next_label = "Výsledok"
			action_button.configure(text=next_label, command=advance_question)

		def advance_question():
			nonlocal question_index
			question_index += 1
			if question_index < len(rounds):
				render_question()
				return
			for button in radio_buttons:
				button.destroy()
			radio_buttons.clear()
			question_label.configure(text="Výsledok" if find_lie else f"Tvoje skóre: {score} z {len(rounds)}")
			progress_label.configure(text="HRA DOKONČENÁ" if find_lie else "KVÍZ DOKONČENÝ")
			if find_lie:
				message, color = f"Odhalené klamstvá: {score} z {len(rounds)}.", CYAN
			elif score == len(rounds):
				message, color = "Perfektné! Sieťový expert ako vyšitý.", GREEN
			elif score >= 4:
				message, color = "Výborne! V sieti sa nestratíš.", CYAN
			else:
				message, color = "Dobrá práca! Skús si ešte pozrieť vysvetlenie.", ORANGE
			feedback_label.configure(text=message, foreground=color)
			action_button.configure(text="Zahrať znova", command=restart_quiz)

		def restart_quiz():
			nonlocal question_index, score, rounds
			rounds = shuffle_questions()
			question_index = 0
			score = 0
			render_question()

		render_question()

	def show_memory_game(self):
		pairs = [
			("Čo prepája miestnu sieť s internetom?", "Router"),
			("Čo prepája zariadenia v jednej LAN?", "Switch"),
			("Čo pripojí mobil bez sieťového kábla?", "Wi-Fi prístupový bod"),
			("Ako sa volá malá jednotka prenášaných dát?", "Dátový paket"),
			("Ktorá časť paketu nesie adresy?", "Hlavička"),
			("Čo filtruje spojenia podľa bezpečnostných pravidiel?", "Firewall"),
			("Ktorá služba prekladá názvy webov na IP adresy?", "DNS"),
			("Ako sa volá fyzická adresa sieťovej karty?", "MAC adresa"),
			("Čo znamená skratka LAN?", "Miestna počítačová sieť"),
			("Ktoré zariadenie poskytuje dáta iným počítačom?", "Server"),
		]
		cards = []
		for pair_index, (question, answer) in enumerate(pairs):
			cards.append((pair_index, "OTÁZKA", question))
			cards.append((pair_index, "ODPOVEĎ", answer))
		random.shuffle(cards)
		revealed = set()
		matched = set()
		first_card = None
		locked = False
		attempts = 0
		active_player = 1
		scores = [0, 0]
		round_id = 0
		card_buttons = []

		window = tk.Toplevel(self.root)
		window.title("Sieťové pexeso")
		window.geometry("1080x800")
		window.minsize(900, 700)
		window.configure(background=BACKGROUND)
		window.transient(self.root)

		tk.Label(
			window, text="SIEŤOVÉ PEXESO", font=("Segoe UI", 17, "bold"),
			foreground=TEXT, background=BACKGROUND,
		).pack(anchor="w", padx=24, pady=(20, 3))
		tk.Label(
			window, text="Nájdi dvojice otázka + odpoveď. Hrajte sa na striedačku.",
			font=("Segoe UI", 10), foreground=MUTED, background=BACKGROUND,
		).pack(anchor="w", padx=24, pady=(0, 10))
		stats_label = tk.Label(
			window, font=("Segoe UI", 9, "bold"), foreground=CYAN,
			background=BACKGROUND,
		)
		stats_label.pack(anchor="w", padx=24, pady=(0, 10))
		grid = tk.Frame(window, background=BACKGROUND)
		grid.pack(fill="both", expand=True, padx=18, pady=4)
		status_label = tk.Label(
			window, text="Otoč dve karty a skús nájsť ich dvojicu.",
			font=("Segoe UI", 10), foreground=TEXT, background=BACKGROUND,
			wraplength=760, height=2,
		)
		status_label.pack(fill="x", padx=24, pady=(8, 4))
		restart_button = tk.Button(
			window, text="Nová hra", command=lambda: restart_game(),
			font=("Segoe UI", 9, "bold"), foreground=TEXT, background="#1c2b42",
			activebackground="#2b405e", activeforeground=TEXT,
			relief="flat", padx=14, pady=7, cursor="hand2",
		)
		restart_button.pack(anchor="e", padx=24, pady=(2, 18))

		def update_stats():
			player_color = CYAN if active_player == 1 else PINK
			stats_label.configure(
				text=(
					f"NA ŤAHU: HRÁČ {active_player}    "
					f"SKÓRE  H1 {scores[0]} : {scores[1]} H2    "
					f"DVOJICE  {len(matched) // 2} / {len(pairs)}    POKUSY  {attempts}"
				),
				foreground=player_color,
			)

		def draw_card(card_index):
			button = card_buttons[card_index]
			if card_index in revealed or card_index in matched:
				pair_index, kind, value = cards[card_index]
				is_question = kind == "OTÁZKA"
				button.configure(
					text=f"{kind}\n\n{value}",
					background="#17364a" if is_question else "#382b43",
					foreground=CYAN if is_question else PINK,
					activebackground="#214a60" if is_question else "#4a3655",
					state="disabled" if card_index in matched else "normal",
				)
			else:
				button.configure(
					text=f"?\n{card_index + 1:02d}", background="#1a2a40",
					foreground=TEXT, activebackground="#29415f", state="normal",
				)

		def resolve_mismatch(first_index, second_index, current_round):
			nonlocal first_card, locked, active_player
			if current_round != round_id:
				return
			revealed.discard(first_index)
			revealed.discard(second_index)
			draw_card(first_index)
			draw_card(second_index)
			first_card = None
			locked = False
			active_player = 2 if active_player == 1 else 1
			update_stats()
			player_color = CYAN if active_player == 1 else PINK
			status_label.configure(
				text=f"Dvojica nesedí. Teraz hráč {active_player}.", foreground=player_color
			)

		def select_card(card_index):
			nonlocal first_card, locked, attempts
			if locked or card_index in revealed or card_index in matched:
				return
			revealed.add(card_index)
			draw_card(card_index)
			if first_card is None:
				first_card = card_index
				player_color = CYAN if active_player == 1 else PINK
				status_label.configure(
					text=f"Hráč {active_player}, otoč ešte jednu kartu.", foreground=player_color
				)
				return

			attempts += 1
			update_stats()
			second_card = card_index
			first_pair, _first_kind, _first_value = cards[first_card]
			second_pair, _second_kind, _second_value = cards[second_card]
			if first_pair == second_pair:
				scores[active_player - 1] += 1
				matched.update((first_card, second_card))
				draw_card(first_card)
				draw_card(second_card)
				first_card = None
				update_stats()
				if len(matched) == len(cards):
					if scores[0] == scores[1]:
						result = f"Remíza! Obaja hráči získali po {scores[0]} dvojíc."
					else:
						winner = 1 if scores[0] > scores[1] else 2
						result = f"Vyhráva hráč {winner}! Kolo trvalo {attempts} pokusov."
					save_error = self._save_game_result("Pexeso", scores[0], len(pairs), attempts)
					status_label.configure(text=result + save_error, foreground=GREEN)
				else:
					status_label.configure(
						text=f"Správna dvojica! Hráč {active_player} získava bod a hrá znovu.",
						foreground=GREEN,
					)
				return

			locked = True
			status_label.configure(text="Táto dvojica nesedí. Zapamätaj si karty!", foreground=ORANGE)
			window.after(
				900,
				lambda first_index=first_card, second_index=second_card, current_round=round_id:
					resolve_mismatch(first_index, second_index, current_round),
			)

		def restart_game():
			nonlocal cards, first_card, locked, attempts, active_player, round_id
			round_id += 1
			cards = [
				(card_index, kind, value)
				for card_index, (question, answer) in enumerate(pairs)
				for kind, value in (("OTÁZKA", question), ("ODPOVEĎ", answer))
			]
			random.shuffle(cards)
			revealed.clear()
			matched.clear()
			first_card = None
			locked = False
			attempts = 0
			active_player = 1
			scores[:] = [0, 0]
			for card_index in range(len(card_buttons)):
				draw_card(card_index)
			update_stats()
			status_label.configure(text="Nové kolo! Začína hráč 1.", foreground=CYAN)

		for card_index in range(len(cards)):
			button = tk.Button(
				grid, text="", command=lambda index=card_index: select_card(index),
				font=("Segoe UI", 9, "bold"), wraplength=160,
				justify="center", width=20, height=5,
				background="#1a2a40", foreground=TEXT,
				activebackground="#29415f", activeforeground=TEXT,
				disabledforeground=TEXT, relief="flat", borderwidth=1,
				cursor="hand2", padx=8, pady=8,
			)
			button.grid(row=card_index // 5, column=card_index % 5, sticky="nsew", padx=5, pady=5)
			card_buttons.append(button)
		for column in range(5):
			grid.columnconfigure(column, weight=1, uniform="card")
		for row in range(4):
			grid.rowconfigure(row, weight=1, uniform="card")
		update_stats()

	def _positions(self):
		width = max(self.canvas.winfo_width(), 1)
		height = max(self.canvas.winfo_height(), 1)
		top = 32
		usable_height = max(height - top - 24, 1)
		return [(x * width, top + y * usable_height) for _, _, _, _, x, y in self.nodes]

	def draw_scene(self, _event=None):
		if not hasattr(self, "nodes"):
			return
		self.canvas.delete("scene")
		width = max(self.canvas.winfo_width(), 1)
		height = max(self.canvas.winfo_height(), 1)
		for x in range(18, width, 34):
			for y in range(16, height, 34):
				self.canvas.create_oval(
					x, y, x + 1.5, y + 1.5, fill="#23314a", outline="", tags="scene"
				)

		positions = self._positions()
		for source, target, color, wireless in self.edges:
			x1, y1 = positions[source]
			x2, y2 = positions[target]
			options = {"dash": (5, 6)} if wireless else {}
			self.canvas.create_line(
				x1, y1, x2, y2, fill="#20334a", width=7, tags="scene", **options
			)
			self.canvas.create_line(
				x1, y1, x2, y2, fill=color, width=1.5, tags="scene", **options
			)

		card_width = min(158, max(118, width * 0.16))
		card_height = 62
		for index, (name, role, icon, color, _, _) in enumerate(self.nodes):
			x, y = positions[index]
			left, top = x - card_width / 2, y - card_height / 2
			right, bottom = x + card_width / 2, y + card_height / 2
			self._rounded_rectangle(left, top, right, bottom, 11, "#132239", "#263b56")
			self.canvas.create_rectangle(
				left + 1, top + 10, left + 4, bottom - 10,
				fill=color, outline="", tags="scene",
			)
			symbol_tag = f"node-symbol-{index}"
			self.canvas.create_oval(
				left + 12, top + 13, left + 46, top + 47,
				fill="#1d3048", outline=color, width=1, tags=("scene", symbol_tag),
			)
			self._draw_node_symbol(
				icon, left + 29, top + 30, color,
				style=self.node_symbol_styles.get(index, "router_puck" if icon == "FW" else "pictogram"),
				tag=symbol_tag,
			)
			self.canvas.tag_bind(
				symbol_tag, "<Button-1>",
				lambda _event, node_index=index: self.show_symbol_options(node_index),
			)
			self.canvas.tag_bind(
				symbol_tag, "<Enter>", lambda _event: self.canvas.configure(cursor="hand2"),
			)
			self.canvas.tag_bind(
				symbol_tag, "<Leave>", lambda _event: self.canvas.configure(cursor=""),
			)
			self.canvas.create_text(
				left + 54, top + 22, text=name, anchor="w", fill=TEXT,
				font=("Segoe UI", 9, "bold"), tags="scene",
			)
			self.canvas.create_text(
				left + 54, top + 39, text=role, anchor="w", fill=MUTED,
				font=("Segoe UI", 6, "bold"), tags="scene",
			)

		if self.colors:
			self._recolor_canvas(self.canvas, self.colors, tag="scene")

	def show_symbol_options(self, node_index):
		name, _role, symbol, color, _, _ = self.nodes[node_index]
		window = tk.Toplevel(self.root)
		window.title(f"Značka: {name}")
		window.geometry("540x270")
		window.minsize(500, 250)
		window.configure(background=BACKGROUND)
		window.transient(self.root)

		tk.Label(
			window, text=f"Vyber značku pre: {name}",
			font=("Segoe UI", 14, "bold"), foreground=TEXT, background=BACKGROUND,
		).pack(anchor="w", padx=20, pady=(18, 12))
		options = (
			("pictogram", "Piktogram", "Obrázok zariadenia"),
			("label", "Skratka", "Písmená v kruhu"),
			("block", "Bloková", "Rámček so skratkou"),
		)
		if symbol == "FW":
			options = (("router_puck", "Valcový router", "Modrý valec so šípkami"),) + options
		option_row = tk.Frame(window, background=BACKGROUND)
		option_row.pack(fill="both", expand=True, padx=14, pady=(0, 16))
		for style, title, description in options:
			option = tk.Frame(
				option_row, background="#132239", highlightbackground="#263b56",
				highlightthickness=1, padx=8, pady=8,
			)
			option.pack(side="left", fill="both", expand=True, padx=5)
			preview = tk.Canvas(
				option, width=82, height=62, background="#132239", highlightthickness=0,
			)
			preview.pack(pady=(0, 6))
			self._draw_node_symbol(
				symbol, 41, 31, color, style=style, canvas=preview, tag="preview",
			)
			tk.Label(
				option, text=title, font=("Segoe UI", 10, "bold"),
				foreground=TEXT, background="#132239",
			).pack()
			tk.Label(
				option, text=description, font=("Segoe UI", 8),
				foreground=MUTED, background="#132239", wraplength=125,
				justify="center",
			).pack(pady=(2, 6))
			tk.Button(
				option, text="Použiť", command=lambda selected=style: apply_style(selected),
			).pack(fill="x")

		def apply_style(style):
			self.node_symbol_styles[node_index] = style
			window.destroy()
			self.draw_scene()

	def _draw_node_symbol(self, symbol, x, y, color, style="pictogram", canvas=None, tag="scene"):
		canvas = canvas or self.canvas
		tags = ("scene", tag)
		if style == "router_puck":
			body = "#00688c"
			canvas.create_oval(
				x - 14, y - 2, x + 14, y + 11, fill=body, outline="", tags=tags,
			)
			canvas.create_rectangle(
				x - 14, y - 4, x + 14, y + 5, fill=body, outline="", tags=tags,
			)
			canvas.create_oval(
				x - 14, y - 10, x + 14, y + 3,
				fill="#007da8", outline="#a9dcf1", tags=tags,
			)
			for start_x, start_y, end_x, end_y in (
				(-11, -6, -2, -4), (1, -5, 5, -8),
				(-1, -2, -5, 1), (11, -1, 2, -3),
			):
				canvas.create_line(
					x + start_x, y + start_y, x + end_x, y + end_y,
					fill="white", width=1.5, arrow=tk.LAST, arrowshape=(3, 4, 2), tags=tags,
				)
			return
		if style == "label":
			canvas.create_text(
				x, y, text=symbol, fill=color, font=("Segoe UI", 7, "bold"), tags=tags,
			)
			return
		if style == "block":
			canvas.create_rectangle(
				x - 12, y - 9, x + 12, y + 9,
				outline=color, fill="#1d3048", width=2, tags=tags,
			)
			canvas.create_text(
				x, y, text=symbol[:3], fill=color, font=("Segoe UI", 6, "bold"), tags=tags,
			)
			return
		common = {"fill": color, "width": 2, "tags": tags}
		if symbol == "NET":
			canvas.create_line(
				x - 11, y + 4, x - 10, y - 1, x - 6, y - 5,
				x - 1, y - 6, x + 3, y - 3, x + 7, y - 3,
				x + 11, y + 1, x + 10, y + 5, x + 6, y + 6,
				x - 7, y + 6, x - 11, y + 4, smooth=True, **common,
			)
		elif symbol == "FW":
			canvas.create_rectangle(x - 5, y - 5, x + 5, y + 5, outline=color, width=2, tags=tags)
			for dx, dy in ((0, -12), (12, 0), (0, 12), (-12, 0)):
				canvas.create_line(x, y, x + dx, y + dy, arrow=tk.LAST, **common)
		elif symbol == "SW":
			canvas.create_rectangle(x - 11, y - 6, x + 11, y + 6, outline=color, width=2, tags=tags)
			for port_x in (-6, -2, 2, 6):
				canvas.create_oval(
					x + port_x - 1, y - 2, x + port_x + 1, y + 2,
					fill=color, outline="", tags=tags,
				)
		elif symbol == "SRV":
			for row_y in (-8, -2, 4):
				canvas.create_rectangle(
					x - 8, y + row_y, x + 8, y + row_y + 4,
					outline=color, width=1.5, tags=tags,
				)
				canvas.create_oval(
					x + 4, y + row_y + 1, x + 6, y + row_y + 3,
					fill=color, outline="", tags=tags,
				)
		elif symbol == "AP":
			canvas.create_line(x, y + 2, x, y + 10, **common)
			canvas.create_line(x - 5, y + 10, x + 5, y + 10, **common)
			for offset in (4, 8):
				canvas.create_line(
					x, y, x - offset, y - offset, smooth=True, **common,
				)
				canvas.create_line(
					x, y, x + offset, y - offset, smooth=True, **common,
				)
		elif symbol in ("PC", "NB"):
			canvas.create_rectangle(x - 10, y - 8, x + 10, y + 5, outline=color, width=2, tags=tags)
			canvas.create_line(x, y + 5, x, y + 9, **common)
			canvas.create_line(x - 5, y + 9, x + 5, y + 9, **common)
			if symbol == "NB":
				canvas.create_line(x - 11, y + 6, x + 11, y + 6, **common)
		elif symbol == "PRN":
			canvas.create_rectangle(x - 9, y - 3, x + 9, y + 7, outline=color, width=2, tags=tags)
			canvas.create_rectangle(x - 5, y - 9, x + 5, y - 3, outline=color, width=2, tags=tags)
			canvas.create_line(x - 5, y + 3, x + 5, y + 3, **common)
		elif symbol == "MOB":
			canvas.create_rectangle(x - 6, y - 11, x + 6, y + 11, outline=color, width=2, tags=tags)
			canvas.create_line(x - 2, y - 7, x + 2, y - 7, width=1, fill=color, tags=tags)
			canvas.create_oval(x - 1, y + 7, x + 1, y + 9, fill=color, outline="", tags=tags)

	def _rounded_rectangle(self, left, top, right, bottom, radius, fill, outline):
		points = [
			left + radius, top, right - radius, top, right, top, right, top + radius,
			right, bottom - radius, right, bottom, right - radius, bottom,
			left + radius, bottom, left, bottom, left, bottom - radius,
			left, top + radius, left, top,
		]
		self.canvas.create_polygon(
			points, smooth=True, fill=fill, outline=outline, width=1, tags="scene"
		)

	def animate(self):
		self.canvas.delete("packets")
		if self.running:
			elapsed = time.monotonic() - self.started_at
			progress_offset = elapsed * self.speed.get() * 0.32
			packet_x = 32 + 216 * (progress_offset % 1)
			self.packet_demo.coords(self.demo_packet, packet_x - 8, 23, packet_x + 8, 35)
			self.packet_demo.coords(self.demo_packet_label, packet_x, 12)
			positions = self._positions()
			for edge_index, (source, target, color, _wireless) in enumerate(self.edges):
				color = self.colors.get(color, color)
				x1, y1 = positions[source]
				x2, y2 = positions[target]
				progress = (progress_offset + edge_index * 0.137) % 1
				x = x1 + (x2 - x1) * progress
				y = y1 + (y2 - y1) * progress
				pulse = 3 + 1.2 * math.sin(elapsed * 7 + edge_index)
				self.canvas.create_oval(
					x - pulse - 3, y - pulse - 3, x + pulse + 3, y + pulse + 3,
					fill=color, outline="", stipple="gray50", tags="packets",
				)
				self.canvas.create_oval(
					x - pulse, y - pulse, x + pulse, y + pulse,
					fill="#ffffff", outline=color, width=2, tags="packets",
				)
		self.root.after(33, self.animate)

	def toggle_animation(self):
		self.running = not self.running
		self.pause_button.configure(text="Pokračovať" if not self.running else "Pozastaviť")


def main():
	root = tk.Tk()
	root.title("Počítačová sieť | Animovaný model")
	root.geometry("1480x900")
	root.minsize(1280, 790)
	root.configure(background=BACKGROUND)
	NetworkAnimation(root)
	root.mainloop()


if __name__ == "__main__":
	main()
