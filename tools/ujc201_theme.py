#!/usr/bin/env python3
"""
ujc201_theme.py - ajouts au theme TWRP (landscape) pour le Jancar UJC201, partages par
apply_twrp_patches.py (source) et ujc201_postprocess.py (image deja compilee).

  - Advanced : entrees Power info / USB / MCU info / touches au volant, et partition boot 32 Mio (zips LibreHU
    embarques dans /system/etc/librehu, flashes par la page de confirmation de TWRP). Elles passent par action_page +
    terminalcommand : la sortie du script s'affiche dans la console (l'action "cmd" n'affiche rien).
  - Page graphique "ujc201_vehicle" (tableau de bord : tension, CPU, ACC / frein / feux, MCU, volant) et
    zone droite de la barre d'etat : valeurs = proprietes systeme ujc201.<nom> posees par touchfix, lues par
    le theme avec %property.ujc201.<nom>% (gere par DataManager::GetValue : aucun patch du binaire TWRP).
Idempotent : le bloc Advanced est entre marqueurs et remplace a chaque passage.
"""
import re

ADV_ANCHOR = '''			<listbox style="advanced_listbox">
				<placement x="%center_x%" y="%row2_y%" w="%content_half_width%" h="%fileselector_install_height%"/>
'''
OLD_NAMES = ['Power info (Vin / CPU)', 'USB: Host mode (USB drive)', 'USB: PC mode (ADB / MTP)',
             'MCU info (firmware version)', 'Steering wheel keys: learn', 'Steering wheel keys: show / test']
BEGIN, END = '<!-- UJC201 begin -->', '<!-- UJC201 end -->'

# Textes traduits des entrees Advanced UJC201, de la page ujc201_vehicle et de la zone droite de la barre d'etat
# ({@id=anglais}, resolus par TWRP dans les noms de listitem, les arguments d'action et les textes). Langues = les 19 de gui/theme/common/languages (TWRP 12.1). TR : meme ordre que EN.
EN = {
    'ujc_dash_btn': 'Vehicle / MCU dashboard',
    'ujc_power_btn': 'Power info (Vin / CPU)',
    'ujc_power_title': 'Power info',
    'ujc_mcuinfo_btn': 'MCU info (firmware version)',
    'ujc_mcuinfo_title': 'MCU info',
    'ujc_learn_btn': 'Steering wheel keys: learn',
    'ujc_show_btn': 'Steering wheel keys: show / test',
    'ujc_keys_title': 'Steering wheel keys',
    'ujc_wheel_toggle': 'Steering wheel keys: on / off',
    'ujc_wheel_reset': 'Steering wheel keys: reset to default table',
    'ujc_usb_host_btn': 'USB: Host mode (USB drive)',
    'ujc_usb_host_title': 'USB: Host mode',
    'ujc_usb_pc_btn': 'USB: PC mode (ADB / MTP)',
    'ujc_usb_pc_title': 'USB: PC mode',
    'ujc_boot32_btn': 'Boot partition: grow to 32 MiB (Android 10+)',
    'ujc_boot10_btn': 'Boot partition: back to 10 MiB',
    'ujc_d_title': 'Vehicle / MCU',
    'ujc_d_sub': 'Live data: Jancar MCU (/dev/ttyS1) + SoC ADC',
    'ujc_d_vin': 'INPUT VOLTAGE',
    'ujc_d_calib': 'Calibrated at 12.02 V (bench)',
    'ujc_d_cpu': 'CPU TEMPERATURE',
    'ujc_d_vehicle': 'VEHICLE',
    'ujc_d_acc': 'Ignition (ACC)',
    'ujc_d_hb': 'Handbrake',
    'ujc_d_ill': 'Lights (ILL)',
    'ujc_d_mcu': 'MCU FIRMWARE',
    'ujc_d_noanswer': 'no answer from MCU',
    'ujc_d_clock': 'MCU clock at boot: %property.ujc201.mcutime%',
    'ujc_d_frames': 'Frames received: %property.ujc201.frames%',
    'ujc_d_proto': 'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protocol JAC_V1',
    'ujc_d_ready': 'PC_READY (1F 01) sent once at boot · no heartbeat on AC8257',
    'ujc_d_wheel': 'STEERING WHEEL',
    'ujc_d_last_key': 'Last key',
    'ujc_d_none_yet': 'none yet',
    'ujc_d_wheel_off': 'steering wheel keys off',
    'ujc_d_keymap': 'Keys in the table: %property.ujc201.keymap%',
    'ujc_d_learn': 'Learn',
    'ujc_d_table': 'Table',
    'ujc_on': 'ON',
    'ujc_off': 'OFF',
    'ujc_sb_hb': 'HB',
    'ujc_sb_ill': 'LIGHTS',
}
ORDER = list(EN)
TR = {
    'cz': [
        'Vozidlo / přehled MCU',
        'Napájení (Vin / CPU)',
        'Napájení',
        'Informace o MCU (verze firmwaru)',
        'Informace o MCU',
        'Tlačítka na volantu: učení',
        'Tlačítka na volantu: zobrazit / test',
        'Tlačítka na volantu',
        'Tlačítka na volantu: zap. / vyp.',
        'Tlačítka na volantu: obnovit výchozí tabulku',
        'USB: režim hostitele (USB disk)',
        'USB: režim hostitele',
        'USB: režim PC (ADB / MTP)',
        'USB: režim PC',
        'Oddíl boot: zvětšit na 32 MiB (Android 10+)',
        'Oddíl boot: zpět na 10 MiB',
        'Vozidlo / MCU',
        'Živá data: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'VSTUPNÍ NAPĚTÍ',
        'Kalibrováno při 12,02 V (zkušební stůl)',
        'TEPLOTA CPU',
        'VOZIDLO',
        'Zapalování (ACC)',
        'Ruční brzda',
        'Světla (ILL)',
        'FIRMWARE MCU',
        'MCU neodpovídá',
        'Hodiny MCU při startu: %property.ujc201.mcutime%',
        'Přijaté rámce: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokol JAC_V1',
        'PC_READY (1F 01) odesláno jednou při startu · na AC8257 bez heartbeatu',
        'VOLANT',
        'Poslední tlačítko',
        'zatím žádné',
        'tlačítka na volantu vypnuta',
        'Tlačítka v tabulce: %property.ujc201.keymap%',
        'Učit',
        'Tabulka',
        'ZAP',
        'VYP',
        'Brzda',
        'Světla',
    ],
    'de': [
        'Fahrzeug / MCU-Übersicht',
        'Stromversorgung (Vin / CPU)',
        'Stromversorgung',
        'MCU-Info (Firmware-Version)',
        'MCU-Info',
        'Lenkradtasten: anlernen',
        'Lenkradtasten: anzeigen / testen',
        'Lenkradtasten',
        'Lenkradtasten: ein / aus',
        'Lenkradtasten: Standardtabelle wiederherstellen',
        'USB: Host-Modus (USB-Stick)',
        'USB: Host-Modus',
        'USB: PC-Modus (ADB / MTP)',
        'USB: PC-Modus',
        'Boot-Partition: auf 32 MiB vergrößern (Android 10+)',
        'Boot-Partition: zurück auf 10 MiB',
        'Fahrzeug / MCU',
        'Live-Daten: Jancar-MCU (/dev/ttyS1) + SoC ADC',
        'EINGANGSSPANNUNG',
        'Kalibriert bei 12,02 V (Prüfstand)',
        'CPU-TEMPERATUR',
        'FAHRZEUG',
        'Zündung (ACC)',
        'Handbremse',
        'Licht (ILL)',
        'MCU-FIRMWARE',
        'keine Antwort vom MCU',
        'MCU-Uhr beim Start: %property.ujc201.mcutime%',
        'Empfangene Frames: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · Protokoll JAC_V1',
        'PC_READY (1F 01) einmal beim Start gesendet · kein Heartbeat auf dem AC8257',
        'LENKRAD',
        'Letzte Taste',
        'noch keine',
        'Lenkradtasten aus',
        'Tasten in der Tabelle: %property.ujc201.keymap%',
        'Anlernen',
        'Tabelle',
        'EIN',
        'AUS',
        'Handbremse',
        'Licht',
    ],
    'el': [
        'Πίνακας οχήματος / MCU',
        'Τροφοδοσία (Vin / CPU)',
        'Τροφοδοσία',
        'Πληροφορίες MCU (έκδοση υλικολογισμικού)',
        'Πληροφορίες MCU',
        'Πλήκτρα τιμονιού: εκμάθηση',
        'Πλήκτρα τιμονιού: προβολή / δοκιμή',
        'Πλήκτρα τιμονιού',
        'Πλήκτρα τιμονιού: ενεργά / ανενεργά',
        'Πλήκτρα τιμονιού: επαναφορά προεπιλεγμένου πίνακα',
        'USB: λειτουργία host (στικάκι USB)',
        'USB: λειτουργία host',
        'USB: λειτουργία PC (ADB / MTP)',
        'USB: λειτουργία PC',
        'Διαμέρισμα boot: αύξηση σε 32 MiB (Android 10+)',
        'Διαμέρισμα boot: επιστροφή στα 10 MiB',
        'Όχημα / MCU',
        'Ζωντανά δεδομένα: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'ΤΑΣΗ ΕΙΣΟΔΟΥ',
        'Βαθμονόμηση στα 12,02 V (πάγκος δοκιμών)',
        'ΘΕΡΜΟΚΡΑΣΙΑ CPU',
        'ΟΧΗΜΑ',
        'Ανάφλεξη (ACC)',
        'Χειρόφρενο',
        'Φώτα (ILL)',
        'ΥΛΙΚΟΛΟΓΙΣΜΙΚΟ MCU',
        'καμία απάντηση από το MCU',
        'Ρολόι MCU κατά την εκκίνηση: %property.ujc201.mcutime%',
        'Ληφθέντα πλαίσια: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · πρωτόκολλο JAC_V1',
        'PC_READY (1F 01) στέλνεται μία φορά στην εκκίνηση · χωρίς heartbeat στο AC8257',
        'ΤΙΜΟΝΙ',
        'Τελευταίο πλήκτρο',
        'κανένα ακόμη',
        'πλήκτρα τιμονιού ανενεργά',
        'Πλήκτρα στον πίνακα: %property.ujc201.keymap%',
        'Εκμάθηση',
        'Πίνακας',
        'ΝΑΙ',
        'ΟΧΙ',
        'Χειρόφρενο',
        'Φώτα',
    ],
    'es': [
        'Panel vehículo / MCU',
        'Alimentación (Vin / CPU)',
        'Alimentación',
        'Info MCU (versión del firmware)',
        'Info MCU',
        'Teclas del volante: aprender',
        'Teclas del volante: mostrar / probar',
        'Teclas del volante',
        'Teclas del volante: activar / desactivar',
        'Teclas del volante: restablecer la tabla predeterminada',
        'USB: modo host (memoria USB)',
        'USB: modo host',
        'USB: modo PC (ADB / MTP)',
        'USB: modo PC',
        'Partición boot: ampliar a 32 MiB (Android 10+)',
        'Partición boot: volver a 10 MiB',
        'Vehículo / MCU',
        'Datos en vivo: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'TENSIÓN DE ENTRADA',
        'Calibrado a 12,02 V (banco de pruebas)',
        'TEMPERATURA CPU',
        'VEHÍCULO',
        'Contacto (ACC)',
        'Freno de mano',
        'Luces (ILL)',
        'FIRMWARE MCU',
        'sin respuesta del MCU',
        'Reloj MCU al arrancar: %property.ujc201.mcutime%',
        'Tramas recibidas: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protocolo JAC_V1',
        'PC_READY (1F 01) enviado una vez al arrancar · sin heartbeat en el AC8257',
        'VOLANTE',
        'Última tecla',
        'ninguna aún',
        'teclas del volante desactivadas',
        'Teclas en la tabla: %property.ujc201.keymap%',
        'Aprender',
        'Tabla',
        'SÍ',
        'NO',
        'Freno',
        'Luces',
    ],
    'fr': [
        'Tableau de bord véhicule / MCU',
        'Alimentation (Vin / CPU)',
        'Alimentation',
        'Infos MCU (version du firmware)',
        'Infos MCU',
        'Touches au volant : apprentissage',
        'Touches au volant : afficher / tester',
        'Touches au volant',
        'Touches au volant : activer / désactiver',
        'Touches au volant : revenir à la table par défaut',
        'USB : mode hôte (clé USB)',
        'USB : mode hôte',
        'USB : mode PC (ADB / MTP)',
        'USB : mode PC',
        'Partition boot : passer à 32 Mio (Android 10+)',
        'Partition boot : revenir à 10 Mio',
        'Véhicule / MCU',
        'Données en direct : MCU Jancar (/dev/ttyS1) + SoC ADC',
        "TENSION D'ENTRÉE",
        'Étalonné à 12,02 V (sur banc)',
        'TEMPÉRATURE CPU',
        'VÉHICULE',
        'Contact (ACC)',
        'Frein à main',
        'Feux (ILL)',
        'FIRMWARE MCU',
        'pas de réponse du MCU',
        'Horloge MCU au démarrage : %property.ujc201.mcutime%',
        'Trames reçues : %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protocole JAC_V1',
        "PC_READY (1F 01) envoyé une fois au démarrage · pas de heartbeat sur l'AC8257",
        'VOLANT',
        'Dernière touche',
        "aucune pour l'instant",
        'touches au volant désactivées',
        'Touches dans la table : %property.ujc201.keymap%',
        'Apprendre',
        'Table',
        'OUI',
        'NON',
        'Frein',
        'Feux',
    ],
    'hu': [
        'Jármű / MCU áttekintés',
        'Tápellátás (Vin / CPU)',
        'Tápellátás',
        'MCU-infó (firmware verzió)',
        'MCU-infó',
        'Kormánygombok: betanítás',
        'Kormánygombok: megjelenítés / teszt',
        'Kormánygombok',
        'Kormánygombok: be / ki',
        'Kormánygombok: alapértelmezett táblázat visszaállítása',
        'USB: gazda mód (pendrive)',
        'USB: gazda mód',
        'USB: PC mód (ADB / MTP)',
        'USB: PC mód',
        'Boot partíció: növelés 32 MiB-ra (Android 10+)',
        'Boot partíció: vissza 10 MiB-ra',
        'Jármű / MCU',
        'Élő adatok: Jancar MCU (/dev/ttyS1) + SoC ADC',
        'BEMENETI FESZÜLTSÉG',
        'Kalibrálva 12,02 V-on (próbapad)',
        'CPU-HŐMÉRSÉKLET',
        'JÁRMŰ',
        'Gyújtás (ACC)',
        'Kézifék',
        'Világítás (ILL)',
        'MCU FIRMWARE',
        'nincs válasz az MCU-tól',
        'MCU óra indításkor: %property.ujc201.mcutime%',
        'Fogadott keretek: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokoll JAC_V1',
        'PC_READY (1F 01) egyszer elküldve induláskor · AC8257-en nincs heartbeat',
        'KORMÁNY',
        'Utolsó gomb',
        'még nincs',
        'kormánygombok kikapcsolva',
        'Gombok a táblázatban: %property.ujc201.keymap%',
        'Betanítás',
        'Táblázat',
        'BE',
        'KI',
        'Kézifék',
        'Világítás',
    ],
    'id': [
        'Dasbor kendaraan / MCU',
        'Info daya (Vin / CPU)',
        'Info daya',
        'Info MCU (versi firmware)',
        'Info MCU',
        'Tombol setir: pelajari',
        'Tombol setir: tampilkan / uji',
        'Tombol setir',
        'Tombol setir: aktif / nonaktif',
        'Tombol setir: kembalikan tabel bawaan',
        'USB: mode host (flashdisk)',
        'USB: mode host',
        'USB: mode PC (ADB / MTP)',
        'USB: mode PC',
        'Partisi boot: perbesar ke 32 MiB (Android 10+)',
        'Partisi boot: kembali ke 10 MiB',
        'Kendaraan / MCU',
        'Data langsung: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'TEGANGAN MASUK',
        'Dikalibrasi pada 12,02 V (meja uji)',
        'SUHU CPU',
        'KENDARAAN',
        'Kontak (ACC)',
        'Rem tangan',
        'Lampu (ILL)',
        'FIRMWARE MCU',
        'tidak ada jawaban dari MCU',
        'Jam MCU saat boot: %property.ujc201.mcutime%',
        'Frame diterima: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokol JAC_V1',
        'PC_READY (1F 01) dikirim sekali saat boot · tanpa heartbeat di AC8257',
        'SETIR',
        'Tombol terakhir',
        'belum ada',
        'tombol setir nonaktif',
        'Tombol dalam tabel: %property.ujc201.keymap%',
        'Pelajari',
        'Tabel',
        'NYALA',
        'MATI',
        'Rem',
        'Lampu',
    ],
    'it': [
        'Cruscotto veicolo / MCU',
        'Alimentazione (Vin / CPU)',
        'Alimentazione',
        'Info MCU (versione firmware)',
        'Info MCU',
        'Tasti al volante: apprendimento',
        'Tasti al volante: mostra / prova',
        'Tasti al volante',
        'Tasti al volante: attiva / disattiva',
        'Tasti al volante: ripristina la tabella predefinita',
        'USB: modalità host (chiavetta USB)',
        'USB: modalità host',
        'USB: modalità PC (ADB / MTP)',
        'USB: modalità PC',
        'Partizione boot: aumenta a 32 MiB (Android 10+)',
        'Partizione boot: torna a 10 MiB',
        'Veicolo / MCU',
        'Dati in tempo reale: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'TENSIONE DI INGRESSO',
        'Calibrato a 12,02 V (banco)',
        'TEMPERATURA CPU',
        'VEICOLO',
        'Accensione (ACC)',
        'Freno a mano',
        'Luci (ILL)',
        'FIRMWARE MCU',
        'nessuna risposta dal MCU',
        "Orologio MCU all'avvio: %property.ujc201.mcutime%",
        'Frame ricevuti: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protocollo JAC_V1',
        "PC_READY (1F 01) inviato una volta all'avvio · nessun heartbeat su AC8257",
        'VOLANTE',
        'Ultimo tasto',
        'nessuno finora',
        'tasti al volante disattivati',
        'Tasti nella tabella: %property.ujc201.keymap%',
        'Apprendi',
        'Tabella',
        'SÌ',
        'NO',
        'Freno',
        'Luci',
    ],
    'nl': [
        'Voertuig / MCU-dashboard',
        'Voeding (Vin / CPU)',
        'Voeding',
        'MCU-info (firmwareversie)',
        'MCU-info',
        'Stuurtoetsen: aanleren',
        'Stuurtoetsen: tonen / testen',
        'Stuurtoetsen',
        'Stuurtoetsen: aan / uit',
        'Stuurtoetsen: standaardtabel herstellen',
        'USB: hostmodus (USB-stick)',
        'USB: hostmodus',
        'USB: pc-modus (ADB / MTP)',
        'USB: pc-modus',
        'Bootpartitie: vergroten naar 32 MiB (Android 10+)',
        'Bootpartitie: terug naar 10 MiB',
        'Voertuig / MCU',
        'Live gegevens: Jancar-MCU (/dev/ttyS1) + SoC ADC',
        'INGANGSSPANNING',
        'Gekalibreerd op 12,02 V (testbank)',
        'CPU-TEMPERATUUR',
        'VOERTUIG',
        'Contact (ACC)',
        'Handrem',
        'Verlichting (ILL)',
        'MCU-FIRMWARE',
        'geen antwoord van de MCU',
        'MCU-klok bij opstarten: %property.ujc201.mcutime%',
        'Ontvangen frames: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protocol JAC_V1',
        'PC_READY (1F 01) eenmaal verzonden bij het opstarten · geen heartbeat op de AC8257',
        'STUUR',
        'Laatste toets',
        'nog geen',
        'stuurtoetsen uit',
        'Toetsen in de tabel: %property.ujc201.keymap%',
        'Aanleren',
        'Tabel',
        'AAN',
        'UIT',
        'Handrem',
        'Lichten',
    ],
    'pl': [
        'Pojazd / panel MCU',
        'Zasilanie (Vin / CPU)',
        'Zasilanie',
        'Informacje o MCU (wersja firmware)',
        'Informacje o MCU',
        'Przyciski na kierownicy: nauka',
        'Przyciski na kierownicy: pokaż / testuj',
        'Przyciski na kierownicy',
        'Przyciski na kierownicy: wł. / wył.',
        'Przyciski na kierownicy: przywróć domyślną tabelę',
        'USB: tryb hosta (pendrive)',
        'USB: tryb hosta',
        'USB: tryb PC (ADB / MTP)',
        'USB: tryb PC',
        'Partycja boot: powiększ do 32 MiB (Android 10+)',
        'Partycja boot: przywróć 10 MiB',
        'Pojazd / MCU',
        'Dane na żywo: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'NAPIĘCIE WEJŚCIOWE',
        'Skalibrowano przy 12,02 V (stanowisko)',
        'TEMPERATURA CPU',
        'POJAZD',
        'Zapłon (ACC)',
        'Hamulec ręczny',
        'Światła (ILL)',
        'FIRMWARE MCU',
        'brak odpowiedzi z MCU',
        'Zegar MCU przy starcie: %property.ujc201.mcutime%',
        'Odebrane ramki: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokół JAC_V1',
        'PC_READY (1F 01) wysyłane raz przy starcie · brak heartbeatu na AC8257',
        'KIEROWNICA',
        'Ostatni przycisk',
        'jeszcze brak',
        'przyciski na kierownicy wyłączone',
        'Przyciski w tabeli: %property.ujc201.keymap%',
        'Naucz',
        'Tabela',
        'WŁ.',
        'WYŁ.',
        'Hamulec',
        'Światła',
    ],
    'pt_BR': [
        'Painel veículo / MCU',
        'Alimentação (Vin / CPU)',
        'Alimentação',
        'Info MCU (versão do firmware)',
        'Info MCU',
        'Teclas do volante: aprender',
        'Teclas do volante: mostrar / testar',
        'Teclas do volante',
        'Teclas do volante: ligar / desligar',
        'Teclas do volante: restaurar a tabela padrão',
        'USB: modo host (pendrive)',
        'USB: modo host',
        'USB: modo PC (ADB / MTP)',
        'USB: modo PC',
        'Partição boot: aumentar para 32 MiB (Android 10+)',
        'Partição boot: voltar para 10 MiB',
        'Veículo / MCU',
        'Dados ao vivo: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'TENSÃO DE ENTRADA',
        'Calibrado em 12,02 V (bancada)',
        'TEMPERATURA DA CPU',
        'VEÍCULO',
        'Ignição (ACC)',
        'Freio de mão',
        'Luzes (ILL)',
        'FIRMWARE DA MCU',
        'sem resposta do MCU',
        'Relógio da MCU na inicialização: %property.ujc201.mcutime%',
        'Quadros recebidos: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protocolo JAC_V1',
        'PC_READY (1F 01) enviado uma vez na inicialização · sem heartbeat no AC8257',
        'VOLANTE',
        'Última tecla',
        'nenhuma ainda',
        'teclas do volante desligadas',
        'Teclas na tabela: %property.ujc201.keymap%',
        'Aprender',
        'Tabela',
        'SIM',
        'NÃO',
        'Freio',
        'Luzes',
    ],
    'pt_PT': [
        'Painel veículo / MCU',
        'Alimentação (Vin / CPU)',
        'Alimentação',
        'Info MCU (versão do firmware)',
        'Info MCU',
        'Teclas do volante: aprender',
        'Teclas do volante: mostrar / testar',
        'Teclas do volante',
        'Teclas do volante: ligar / desligar',
        'Teclas do volante: repor a tabela predefinida',
        'USB: modo anfitrião (pen USB)',
        'USB: modo anfitrião',
        'USB: modo PC (ADB / MTP)',
        'USB: modo PC',
        'Partição boot: aumentar para 32 MiB (Android 10+)',
        'Partição boot: voltar a 10 MiB',
        'Veículo / MCU',
        'Dados em tempo real: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'TENSÃO DE ENTRADA',
        'Calibrado a 12,02 V (bancada)',
        'TEMPERATURA DA CPU',
        'VEÍCULO',
        'Ignição (ACC)',
        'Travão de mão',
        'Luzes (ILL)',
        'FIRMWARE DA MCU',
        'sem resposta do MCU',
        'Relógio da MCU no arranque: %property.ujc201.mcutime%',
        'Tramas recebidas: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protocolo JAC_V1',
        'PC_READY (1F 01) enviado uma vez no arranque · sem heartbeat no AC8257',
        'VOLANTE',
        'Última tecla',
        'nenhuma ainda',
        'teclas do volante desligadas',
        'Teclas na tabela: %property.ujc201.keymap%',
        'Aprender',
        'Tabela',
        'SIM',
        'NÃO',
        'Travão',
        'Luzes',
    ],
    'ru': [
        'Автомобиль / панель MCU',
        'Питание (Vin / CPU)',
        'Питание',
        'Сведения о MCU (версия прошивки)',
        'Сведения о MCU',
        'Кнопки на руле: обучение',
        'Кнопки на руле: показать / проверить',
        'Кнопки на руле',
        'Кнопки на руле: вкл. / выкл.',
        'Кнопки на руле: вернуть таблицу по умолчанию',
        'USB: режим хоста (флешка)',
        'USB: режим хоста',
        'USB: режим ПК (ADB / MTP)',
        'USB: режим ПК',
        'Раздел boot: увеличить до 32 МиБ (Android 10+)',
        'Раздел boot: вернуть 10 МиБ',
        'Автомобиль / MCU',
        'Данные в реальном времени: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'ВХОДНОЕ НАПРЯЖЕНИЕ',
        'Калибровка при 12,02 V (стенд)',
        'ТЕМПЕРАТУРА CPU',
        'АВТОМОБИЛЬ',
        'Зажигание (ACC)',
        'Стояночный тормоз',
        'Фары (ILL)',
        'ПРОШИВКА MCU',
        'MCU не отвечает',
        'Часы MCU при запуске: %property.ujc201.mcutime%',
        'Принято кадров: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · протокол JAC_V1',
        'PC_READY (1F 01) отправляется один раз при запуске · без heartbeat на AC8257',
        'РУЛЬ',
        'Последняя кнопка',
        'пока нет',
        'кнопки на руле выключены',
        'Кнопок в таблице: %property.ujc201.keymap%',
        'Обучить',
        'Таблица',
        'ВКЛ',
        'ВЫКЛ',
        'Тормоз',
        'Фары',
    ],
    'sk': [
        'Vozidlo / prehľad MCU',
        'Napájanie (Vin / CPU)',
        'Napájanie',
        'Informácie o MCU (verzia firmvéru)',
        'Informácie o MCU',
        'Tlačidlá na volante: učenie',
        'Tlačidlá na volante: zobraziť / test',
        'Tlačidlá na volante',
        'Tlačidlá na volante: zap. / vyp.',
        'Tlačidlá na volante: obnoviť predvolenú tabuľku',
        'USB: režim hostiteľa (USB kľúč)',
        'USB: režim hostiteľa',
        'USB: režim PC (ADB / MTP)',
        'USB: režim PC',
        'Oddiel boot: zväčšiť na 32 MiB (Android 10+)',
        'Oddiel boot: späť na 10 MiB',
        'Vozidlo / MCU',
        'Živé údaje: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'VSTUPNÉ NAPÄTIE',
        'Kalibrované pri 12,02 V (skúšobný stôl)',
        'TEPLOTA CPU',
        'VOZIDLO',
        'Zapaľovanie (ACC)',
        'Ručná brzda',
        'Svetlá (ILL)',
        'FIRMVÉR MCU',
        'MCU neodpovedá',
        'Hodiny MCU pri štarte: %property.ujc201.mcutime%',
        'Prijaté rámce: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokol JAC_V1',
        'PC_READY (1F 01) odoslané raz pri štarte · na AC8257 bez heartbeatu',
        'VOLANT',
        'Posledné tlačidlo',
        'zatiaľ žiadne',
        'tlačidlá na volante vypnuté',
        'Tlačidlá v tabuľke: %property.ujc201.keymap%',
        'Naučiť',
        'Tabuľka',
        'ZAP',
        'VYP',
        'Brzda',
        'Svetlá',
    ],
    'sl': [
        'Vozilo / pregled MCU',
        'Napajanje (Vin / CPU)',
        'Napajanje',
        'Podatki o MCU (različica vdelane programske opreme)',
        'Podatki o MCU',
        'Tipke na volanu: učenje',
        'Tipke na volanu: prikaz / preizkus',
        'Tipke na volanu',
        'Tipke na volanu: vklop / izklop',
        'Tipke na volanu: ponastavi privzeto tabelo',
        'USB: način gostitelja (ključek USB)',
        'USB: način gostitelja',
        'USB: način PC (ADB / MTP)',
        'USB: način PC',
        'Razdelek boot: povečaj na 32 MiB (Android 10+)',
        'Razdelek boot: nazaj na 10 MiB',
        'Vozilo / MCU',
        'Podatki v živo: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'VHODNA NAPETOST',
        'Umerjeno pri 12,02 V (preizkusna miza)',
        'TEMPERATURA CPE',
        'VOZILO',
        'Kontakt (ACC)',
        'Ročna zavora',
        'Luči (ILL)',
        'PROGRAMSKA OPREMA MCU',
        'MCU se ne odziva',
        'Ura MCU ob zagonu: %property.ujc201.mcutime%',
        'Prejeti okvirji: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokol JAC_V1',
        'PC_READY (1F 01) poslan enkrat ob zagonu · brez heartbeata na AC8257',
        'VOLAN',
        'Zadnja tipka',
        'še nobene',
        'tipke na volanu izklopljene',
        'Tipke v tabeli: %property.ujc201.keymap%',
        'Nauči',
        'Tabela',
        'VKL',
        'IZK',
        'Zavora',
        'Luči',
    ],
    'sv': [
        'Fordon / MCU-översikt',
        'Strömförsörjning (Vin / CPU)',
        'Strömförsörjning',
        'MCU-info (firmwareversion)',
        'MCU-info',
        'Rattknappar: lär in',
        'Rattknappar: visa / testa',
        'Rattknappar',
        'Rattknappar: på / av',
        'Rattknappar: återställ standardtabellen',
        'USB: värdläge (USB-minne)',
        'USB: värdläge',
        'USB: PC-läge (ADB / MTP)',
        'USB: PC-läge',
        'Boot-partition: öka till 32 MiB (Android 10+)',
        'Boot-partition: tillbaka till 10 MiB',
        'Fordon / MCU',
        'Livedata: Jancar-MCU (/dev/ttyS1) + SoC ADC',
        'INSPÄNNING',
        'Kalibrerad vid 12,02 V (bänk)',
        'CPU-TEMPERATUR',
        'FORDON',
        'Tändning (ACC)',
        'Handbroms',
        'Belysning (ILL)',
        'MCU-FIRMWARE',
        'inget svar från MCU',
        'MCU-klocka vid start: %property.ujc201.mcutime%',
        'Mottagna ramar: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokoll JAC_V1',
        'PC_READY (1F 01) skickas en gång vid start · ingen heartbeat på AC8257',
        'RATT',
        'Senaste knapp',
        'ingen ännu',
        'rattknappar av',
        'Knappar i tabellen: %property.ujc201.keymap%',
        'Lär in',
        'Tabell',
        'PÅ',
        'AV',
        'Handbroms',
        'Ljus',
    ],
    'tr': [
        'Araç / MCU paneli',
        'Güç bilgisi (Vin / CPU)',
        'Güç bilgisi',
        'MCU bilgisi (yazılım sürümü)',
        'MCU bilgisi',
        'Direksiyon tuşları: öğret',
        'Direksiyon tuşları: göster / test et',
        'Direksiyon tuşları',
        'Direksiyon tuşları: aç / kapat',
        'Direksiyon tuşları: varsayılan tabloya sıfırla',
        'USB: ana makine modu (USB bellek)',
        'USB: ana makine modu',
        'USB: PC modu (ADB / MTP)',
        'USB: PC modu',
        "Boot bölümü: 32 MiB'ye büyüt (Android 10+)",
        "Boot bölümü: 10 MiB'ye geri dön",
        'Araç / MCU',
        'Canlı veri: Jancar MCU (/dev/ttyS1) + SoC ADC',
        'GİRİŞ GERİLİMİ',
        "12,02 V'ta kalibre edildi (test tezgâhı)",
        'CPU SICAKLIĞI',
        'ARAÇ',
        'Kontak (ACC)',
        'El freni',
        'Farlar (ILL)',
        'MCU YAZILIMI',
        'MCU yanıt vermiyor',
        'Açılışta MCU saati: %property.ujc201.mcutime%',
        'Alınan çerçeveler: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · protokol JAC_V1',
        "PC_READY (1F 01) açılışta bir kez gönderilir · AC8257'de heartbeat yok",
        'DİREKSİYON',
        'Son tuş',
        'henüz yok',
        'direksiyon tuşları kapalı',
        'Tablodaki tuşlar: %property.ujc201.keymap%',
        'Öğret',
        'Tablo',
        'AÇIK',
        'KAPALI',
        'El freni',
        'Farlar',
    ],
    'uk': [
        'Автомобіль / панель MCU',
        'Живлення (Vin / CPU)',
        'Живлення',
        'Відомості про MCU (версія прошивки)',
        'Відомості про MCU',
        'Кнопки на кермі: навчання',
        'Кнопки на кермі: показати / перевірити',
        'Кнопки на кермі',
        'Кнопки на кермі: увімк. / вимк.',
        'Кнопки на кермі: повернути типову таблицю',
        'USB: режим хоста (флешка)',
        'USB: режим хоста',
        'USB: режим ПК (ADB / MTP)',
        'USB: режим ПК',
        'Розділ boot: збільшити до 32 МіБ (Android 10+)',
        'Розділ boot: повернути 10 МіБ',
        'Автомобіль / MCU',
        'Дані в реальному часі: MCU Jancar (/dev/ttyS1) + SoC ADC',
        'ВХІДНА НАПРУГА',
        'Калібрування при 12,02 V (стенд)',
        'ТЕМПЕРАТУРА CPU',
        'АВТОМОБІЛЬ',
        'Запалювання (ACC)',
        'Стоянкове гальмо',
        'Фари (ILL)',
        'ПРОШИВКА MCU',
        'MCU не відповідає',
        'Годинник MCU під час запуску: %property.ujc201.mcutime%',
        'Отримано кадрів: %property.ujc201.frames%',
        'HK32C030 (Cortex-M0) · /dev/ttyS1 115200 8N1 · протокол JAC_V1',
        'PC_READY (1F 01) надсилається один раз під час запуску · без heartbeat на AC8257',
        'КЕРМО',
        'Остання кнопка',
        'поки немає',
        'кнопки на кермі вимкнено',
        'Кнопок у таблиці: %property.ujc201.keymap%',
        'Навчити',
        'Таблиця',
        'УВІМК',
        'ВИМК',
        'Гальмо',
        'Фари',
    ],
}
SB, SE = '<!-- UJC201 strings begin -->', '<!-- UJC201 strings end -->'

def t(i):
    """reference a un texte traduit du theme"""
    return '{@%s=%s}' % (i, EN[i])

def esc(v):
    return v.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def language(code, s):
    """ajoute les textes ujc_* au fichier de langue <code>.xml (anglais pour un code inconnu) ; idempotent"""
    s = re.sub(r'[ \t]*' + re.escape(SB) + r'.*?' + re.escape(SE) + r'\n', '', s, flags=re.S)
    vals = TR.get(code, [EN[k] for k in ORDER])
    assert len(vals) == len(ORDER), code
    blk = '\t\t' + SB + '\n' + ''.join('\t\t<string name="%s">%s</string>\n' % (k, esc(v))
                                       for k, v in zip(ORDER, vals)) + '\t\t' + SE + '\n'
    i = s.rfind('</resources>')
    if i < 0:
        raise SystemExit('ujc201_theme: </resources> introuvable (%s.xml)' % code)
    j = s.rfind('\n', 0, i) + 1
    return s[:j] + blk + s[j:]

def term_actions(cmd, title, back, ind):
    """sortie du script dans la console : action_page + terminalcommand (sortie ligne par ligne)"""
    t = '\t' * ind
    return ''.join('%s<action function="%s">%s</action>\n' % (t, f, v) for f, v in [
        ('set', 'tw_back=' + back), ('set', 'tw_has_action2=0'), ('set', 'tw_has_cancel=0'),
        ('set', 'tw_action=terminalcommand'), ('set', 'tw_action_param=' + cmd),
        ('set', 'tw_action_text1=' + title), ('set', 'tw_action_text2='),
        ('set', 'tw_complete_text1=' + title), ('page', 'action_page')])

def term_item(name, cmd, title):
    return ('\t\t\t\t<listitem name="%s">\n\t\t\t\t\t<actions>\n%s\t\t\t\t\t</actions>\n\t\t\t\t</listitem>\n'
            % (name, term_actions(cmd, title, 'advanced', 6)))

# Zips TWRP de LibreHU embarques dans l'image (CI : release latest-rc-4.19.325 du noyau), flashes comme un
# zip choisi dans Install : file d'attente puis page de confirmation (glisser pour flasher) de TWRP
ZIP_DIR = '/system/etc/librehu'

def zip_item(name, zipname):
    return ('\t\t\t\t<listitem name="%s">\n\t\t\t\t\t<actions>\n'
            '\t\t\t\t\t\t<action function="set">tw_filename=%s/%s</action>\n'
            '\t\t\t\t\t\t<action function="queuezip"></action>\n'
            '\t\t\t\t\t\t<action function="page">flash_confirm</action>\n'
            '\t\t\t\t\t</actions>\n\t\t\t\t</listitem>\n' % (name, ZIP_DIR, zipname))

def adv_block(dash):
    s = '\t\t\t\t' + BEGIN + '\n'
    if dash:
        s += ('\t\t\t\t<listitem name="%s">\n'
              '\t\t\t\t\t<action function="page">ujc201_vehicle</action>\n\t\t\t\t</listitem>\n' % t('ujc_dash_btn'))
    s += term_item(t('ujc_power_btn'), '/system/bin/powerinfo', t('ujc_power_title'))
    s += term_item(t('ujc_mcuinfo_btn'), '/system/bin/mcuinfo', t('ujc_mcuinfo_title'))
    s += term_item(t('ujc_learn_btn'), '/system/bin/wheelkeys learn', t('ujc_learn_btn'))
    s += term_item(t('ujc_show_btn'), '/system/bin/wheelkeys show', t('ujc_keys_title'))
    s += term_item(t('ujc_wheel_toggle'), '/system/bin/wheelkeys toggle', t('ujc_wheel_toggle'))
    s += term_item(t('ujc_wheel_reset'), '/system/bin/wheelkeys reset', t('ujc_wheel_reset'))
    s += term_item(t('ujc_usb_host_btn'), '/system/bin/usbmode host', t('ujc_usb_host_title'))
    s += term_item(t('ujc_usb_pc_btn'), '/system/bin/usbmode device', t('ujc_usb_pc_title'))
    s += zip_item(t('ujc_boot32_btn'), 'librehu_boot32_twrp.zip')
    s += zip_item(t('ujc_boot10_btn'), 'librehu_boot32_restore_twrp.zip')
    return s + '\t\t\t\t' + END + '\n'

# ---------------------------------------------------------------- page graphique (coordonnees du theme 1920x1200)
CARD, TRACK, ACC, GREEN, AMBER, RED, GREY, WHITE = '#262626', '#3A3A3A', '#0090CA', '#4CAF50', '#FFB300', '#F44336', '#9E9E9E', '#EEEEEE'

def fill(x, y, w, h, col, cond=''):
    return '\t\t\t<fill color="%s">%s<placement x="%d" y="%d" w="%d" h="%d"/></fill>\n' % (col, cond, x, y, w, h)

def text(x, y, s, font='font_m', col=WHITE, pl=0, c=''):
    """c = condition(s) de visibilite (cond(...)), evaluees par TWRP"""
    return ('\t\t\t<text color="%s">%s<font resource="%s"/><placement x="%d" y="%d" placement="%d"/><text>%s</text></text>\n'
            % (col, c, font, x, y, pl, s))

def cond(var, val, op=None):
    return '<condition var1="%s"%s var2="%s"/>' % (var, ' op="%s"' % op if op else '', val)

def gauge(x, y, var, colors, labels):
    """10 segments : le segment k s'allume si property.ujc201.<var> > k (touchfix ecrit 0..10)"""
    s = ''
    for k in range(10):
        sx = x + k * 53
        s += fill(sx, y, 47, 36, TRACK)
        s += fill(sx, y, 47, 36, colors[k], cond('property.ujc201.' + var, k, '&gt;'))
    s += text(x, y + 50, labels[0], 'font_s', GREY)
    s += text(x + 263, y + 50, labels[1], 'font_s', GREY, 5)
    s += text(x + 527, y + 50, labels[2], 'font_s', GREY, 1)
    return s

STATES = ('ON', 'OFF', '--')

def state_txt(v):
    return {'ON': t('ujc_on'), 'OFF': t('ujc_off')}.get(v, v)

def pill(x, y, label, var, on_col):
    s = text(x, y + 22, label, 'font_m')
    px = x + 328
    s += fill(px, y + 8, 200, 64, TRACK)
    s += fill(px, y + 8, 200, 64, on_col, cond('property.ujc201.' + var, 'ON'))
    for v in STATES:          # ON / OFF / -- (touchfix) -> texte traduit
        s += text(px + 100, y + 40, state_txt(v), 'font_m', WHITE, 4, cond('property.ujc201.' + var, v))
    return s

def button(x, y, w, h, label, cmd, title):
    return ('\t\t\t<button>\n\t\t\t\t<placement x="%d" y="%d" w="%d" h="%d"/>\n\t\t\t\t<fill color="%s"/>\n'
            '\t\t\t\t<highlight color="%%highlight_color%%"/>\n\t\t\t\t<font resource="font_m" color="#FFFFFF"/>\n'
            '\t\t\t\t<text>%s</text>\n\t\t\t\t<actions>\n%s\t\t\t\t</actions>\n\t\t\t</button>\n'
            % (x, y, w, h, ACC, label, term_actions(cmd, title, 'ujc201_vehicle', 5)))

def dash_page():
    p = '\t\t<page name="ujc201_vehicle">\n\t\t\t<template name="page"/>\n'
    p += text(144, 60, t('ujc_d_title'), 'font_l')
    p += text(144, 126, t('ujc_d_sub'), 'font_m')
    Y1, Y2, H = 216, 660, 420
    # tension d'entree
    x = 48
    p += fill(x, Y1, 592, H, CARD)
    p += text(x + 32, Y1 + 26, t('ujc_d_vin'), 'font_s', ACC)
    p += text(x + 32, Y1 + 66, '%property.ujc201.vin1% V', 'ujc_xl')
    p += text(x + 32, Y1 + 190, 'PMIC VCDT: %property.ujc201.vin2% V', 'font_m', GREY)
    p += gauge(x + 32, Y1 + 270, 'vinseg', [RED] * 4 + [AMBER] * 2 + [GREEN] * 4, ['9 V', '12 V', '15 V'])
    p += text(x + 32, Y1 + 366, t('ujc_d_calib'), 'font_s', GREY)
    # CPU
    x = 664
    p += fill(x, Y1, 592, H, CARD)
    p += text(x + 32, Y1 + 26, t('ujc_d_cpu'), 'font_s', ACC)
    p += text(x + 32, Y1 + 66, '%property.ujc201.cpu% °C', 'ujc_xl')
    p += text(x + 32, Y1 + 190, 'AC8257 · thermal_zone1', 'font_m', GREY)
    p += gauge(x + 32, Y1 + 270, 'cpuseg', [GREEN] * 5 + [AMBER] * 3 + [RED] * 2, ['30', '60', '90 °C'])
    # vehicule
    x = 1280
    p += fill(x, Y1, 592, H, CARD)
    p += text(x + 32, Y1 + 26, t('ujc_d_vehicle'), 'font_s', ACC)
    p += pill(x + 32, Y1 + 80, t('ujc_d_acc'), 'acc', GREEN)
    p += pill(x + 32, Y1 + 190, t('ujc_d_hb'), 'hb', GREEN)
    p += pill(x + 32, Y1 + 300, t('ujc_d_ill'), 'ill', AMBER)
    # MCU
    x = 48
    p += fill(x, Y2, 1208, H, CARD)
    p += text(x + 32, Y2 + 26, t('ujc_d_mcu'), 'font_s', ACC)
    nv = 'no answer from MCU'           # valeur de touchfix sans reponse du MCU
    p += text(x + 32, Y2 + 70, t('ujc_d_noanswer'), 'keylabel', WHITE, 0, cond('property.ujc201.mcuver', nv))
    p += text(x + 32, Y2 + 70, '%property.ujc201.mcuver%', 'keylabel', WHITE, 0, cond('property.ujc201.mcuver', nv, '!='))
    p += text(x + 32, Y2 + 170, t('ujc_d_clock'), 'font_m')
    p += text(x + 32, Y2 + 230, t('ujc_d_frames'), 'font_m')
    p += text(x + 32, Y2 + 310, t('ujc_d_proto'), 'font_s', GREY)
    p += text(x + 32, Y2 + 356, t('ujc_d_ready'), 'font_s', GREY)
    # volant
    x = 1280
    p += fill(x, Y2, 592, H, CARD)
    p += text(x + 32, Y2 + 26, t('ujc_d_wheel'), 'font_s', ACC)
    p += text(x + 32, Y2 + 80, t('ujc_d_last_key'), 'font_s', GREY)
    kv = {'none yet': t('ujc_d_none_yet'), 'steering wheel off': t('ujc_d_wheel_off')}   # valeurs fixes de touchfix
    for v, lab in kv.items():
        p += text(x + 32, Y2 + 118, lab, 'font_l', WHITE, 0, cond('property.ujc201.key', v))
    p += text(x + 32, Y2 + 118, '%property.ujc201.key%', 'font_l', WHITE, 0,
              ''.join(cond('property.ujc201.key', v, '!=') for v in kv))
    p += text(x + 32, Y2 + 200, t('ujc_d_keymap'), 'font_m', GREY)
    p += button(x + 32, Y2 + 296, 256, 92, t('ujc_d_learn'), '/system/bin/wheelkeys learn', t('ujc_learn_btn'))
    p += button(x + 304, Y2 + 296, 256, 92, t('ujc_d_table'), '/system/bin/wheelkeys show', t('ujc_keys_title'))
    p += ('\t\t\t<action>\n\t\t\t\t<touch key="home"/>\n\t\t\t\t<action function="page">main</action>\n\t\t\t</action>\n'
          '\t\t\t<action>\n\t\t\t\t<touch key="back"/>\n\t\t\t\t<action function="page">advanced</action>\n\t\t\t</action>\n'
          '\t\t</page>\n')
    return p

CAR_ANCHOR = '''				<text>{@battery_pct=Battery: %tw_battery%}</text>
			</text>
'''
CB, CE = '<!-- UJC201 car begin -->', '<!-- UJC201 car end -->'

def car_block():
    """zone droite de la barre d'etat : un texte par combinaison ACC / frein / feux (3 x 3 x 3), pour traduire les
    etats ON / OFF de touchfix ; TWRP n'affiche que celui dont les 3 conditions sont vraies. Les conditions sur
    property.* sont reevaluees par ujc201_props_update (patch gui/pages.cpp) ; sans ce patch, au changement de page."""
    s = '\t\t\t' + CB + '\n'
    for a in STATES:
        for h in STATES:
            for l in STATES:
                c = (cond('property.ujc201.acc', a) + cond('property.ujc201.hb', h) + cond('property.ujc201.ill', l))
                s += ('\t\t\t<text color="%%text_color%%">%s<font resource="font_m"/>'
                      '<placement x="%%indent_right%%" y="%%row1_header_y%%" placement="1"/><text>ACC %s   %s %s   %s %s</text></text>\n'
                      % (c, state_txt(a), t('ujc_sb_hb'), state_txt(h), t('ujc_sb_ill'), state_txt(l)))
    return s + '\t\t\t' + CE + '\n'

BANNER_ANCHOR = '''			<action>
				<touch key="power"/>
				<action function="togglebacklight"/>
'''
BB, BE = '<!-- UJC201 banner begin -->', '<!-- UJC201 banner end -->'

def banner():
    """bandeau sur la barre de navigation (fin du template "page" = dessine au-dessus du contenu des pages) :
    propriete ujc201.pop_k = W (avertissement) / K (touche volant) / I (invite), pop_t titre, pop_x detail"""
    s = '\t\t\t' + BB + '\n'
    for k, col in (('W', AMBER), ('K', ACC), ('I', '#2E7D32')):
        s += fill(0, 1104, 1920, 96, col, cond('property.ujc201.pop_k', k))
    for c, op in (('#1A1A1A', None), ('#FFFFFF', '!=')):
        k = cond('property.ujc201.pop_k', 'W', op)
        s += ('\t\t\t<text color="%s">%s<font resource="font_m"/><placement x="48" y="1133"/>'
              '<text>%%property.ujc201.pop_t%%</text></text>\n' % (c, k))
        s += ('\t\t\t<text color="%s">%s<font resource="font_s"/><placement x="1872" y="1136" placement="1"/>'
              '<text>%%property.ujc201.pop_x%%</text></text>\n' % (c, k))
    return s + '\t\t\t' + BE + '\n'

FONT_ANCHOR = '<font name="font_l" filename="RobotoCondensed-Regular.ttf" size="42"/>'
FONT_XL = '\n\t\t<font name="ujc_xl" filename="RobotoCondensed-Regular.ttf" size="88"/>'

def apply(landscape, ui, dash=True, banner_on=False):
    """retourne (landscape, ui, journal) modifies ; banner_on = fenetres par bandeau du theme
    (binaire sans le patch gui/pages.cpp qui dessine les fenetres lui-meme)"""
    out = []
    ui = re.sub(r'[ \t]*' + re.escape(BB) + r'.*?' + re.escape(BE) + r'\n', '', ui, flags=re.S)
    if banner_on and BANNER_ANCHOR in ui:
        ui = ui.replace(BANNER_ANCHOR, banner() + BANNER_ANCHOR, 1)
        out.append('fenetres : bandeau du theme')
    # barre d'etat : zone droite (ACC / frein / feux) ; remplace l'ancienne variable %tw_ujc201_car%
    ui = re.sub(r'\n\t\t\t<text color="%text_color%">\n\t\t\t\t<font resource="font_[ms]"/>\n\t\t\t\t<placement x="%indent_right%" '
                r'y="%row1_header_y%" placement="1"/>\n\t\t\t\t<text>%(tw_ujc201_car|property\.ujc201\.car)%</text>\n\t\t\t</text>\n', '', ui)
    ui = re.sub(r'[ \t]*' + re.escape(CB) + r'.*?' + re.escape(CE) + r'\n', '', ui, flags=re.S)
    if CAR_ANCHOR in ui:
        ui = ui.replace(CAR_ANCHOR, CAR_ANCHOR + car_block(), 1)
        out.append("barre d'etat : zone droite")
    else:
        out.append('ATTENTION : ancre batterie introuvable (barre vehicule en mode compact)')
    # bloc Advanced : on retire l'ancien (marqueurs ou anciennes entrees "cmd") puis on remet le bloc
    landscape = re.sub(r'[ \t]*' + re.escape(BEGIN) + r'.*?' + re.escape(END) + r'\n', '', landscape, flags=re.S)
    for n in OLD_NAMES:
        landscape = re.sub(r'[ \t]*<listitem name="%s">.*?</listitem>\n' % re.escape(n), '', landscape, flags=re.S)
    if ADV_ANCHOR in landscape:
        landscape = landscape.replace(ADV_ANCHOR, ADV_ANCHOR + adv_block(dash), 1)
        out.append('Advanced : entrees UJC201 (sortie console)' + (' + tableau de bord' if dash else ''))
    else:
        out.append('ATTENTION : liste Advanced introuvable')
    landscape = re.sub(r'\t\t<page name="ujc201_vehicle">.*?</page>\n', '', landscape, flags=re.S)
    if dash:
        i = landscape.rfind('\t</pages>')
        landscape = landscape[:i] + dash_page() + landscape[i:]
        if 'name="ujc_xl"' not in ui and FONT_ANCHOR in ui:
            ui = ui.replace(FONT_ANCHOR, FONT_ANCHOR + FONT_XL, 1)
        out.append('page ujc201_vehicle')
    return landscape, ui, out
