# Development State — OpenCore-W (OCLP fork)

> **File di stato per l'agente**: LEGGERE QUESTO FILE ALL'INIZIO DI OGNI SESSIONE
> (anche con resume) PRIMA di analizzare il progetto. Aggiornare dopo ogni lavoro rilevante.

Ultimo aggiornamento: 2026-10-15 (3.0.0+w4: fix grafico MacBookPro13,3 + PSP 2.0.3 + icona)

---

## 1. Identità del progetto

- **OpenCore-W** (cartella `OCLP-W-main`): fork personale di Andre Rizzo di
  [dortania/OpenCore-Legacy-Patcher](https://github.com/dortania/OpenCore-Legacy-Patcher).
- **SOLO LOCALE, nessun remote git** (decisione dell'utente, 2026-09-03). Non pushare nulla.
- Base: upstream OCLP `main` 2.5.0 — **fermo al 2026-03-19** (ultimo commit `b9df76ebdf`).
  Branch upstream `macos-next` (3.0.0): stantio dal 2025-12-04, lavoro Tahoe già in main.
- Obiettivo: OCLP general-purpose con **supporto macOS Tahoe (26)** mantenendo l'ampiezza
  completa dei patchset (grafica inclusa) e componenti aggiornati.
- Nome versione nel codice: `patcher_version = "2.5.9"` in `constants.py` (commento "fork of OCLP").

## 2. Versione e commit correnti

- **Branch attivo: `oclpw-3.0`** — HEAD dopo il commit di w9 (fix mount payload).
  Il branch `main` resta sulla vecchia linea 2.5.13 (storico). Tag di sicurezza: `pre-w8-merge` (`bede1c0`).
- **Versione corrente: 3.0.0+w9** (base OCLP **3.0.0-rc.6**; w8 = merge `9970665` + fix BridgePatcher,
  w9 = fix del mount payload).
  Artefatti aggiornati il 2026-12-26: `dist/OpenCore-W.app` = 3.0.0+w9, `/Applications/OpenCore-W.app` = 3.0.0+w9,
  `USB-OCLP-W/` = 3.0.0+w9 (app + 3 PKG).
  ⚠️ **Copia canonica** `/Library/Application Support/Dortania/` è ancora indietro: richiede `sudo` →
  l'utente deve rieseguire `USB-OCLP-W/2-Installa-Automazioni.command`.
  Componenti: OpenCore **1.0.7** (pin), **PSP 2.0.14**, kext Wi-Fi aggiornati
  (`LegacyWiFiCompat 1.0.0`, `IOSkywalkFamily 1.2.1`, `IO80211FamilyLegacy 1.0.1`,
  `AirPortBrcmNIC-Tahoe 1.0.1`).
- ✅ **Panic HID all'arresto/riavvio su Tahoe: RISOLTO e poi RAFFINATO.** La patch kernel
  `IOHIDFamily USB topcase panic` è attiva dall'EFI (w3) e **in w6 è stata corretta** secondo upstream
  (`2d1b3fe`, `b7a0e07`): ora usa `Find`/`Replace` espliciti con `Count=1` e `Find` di 112 byte invece
  della sola `Base`, quindi l'applicazione è deterministica. Verificato nell'EFI generata in w6
  (`Enabled=True Count=1 Find=112 byte`). Tastiera e trackpad restano pienamente funzionanti: i kext
  HID/USB (AppleUSBTopCase, AppleUSBMultitouch) **non** vanno rimossi. Storia in §4.17.
  ⏳ Da fare (utente): rigenerare la EFI con la w6 e ritestare spegnimento/riavvio.
- **Componenti**: OpenCore **1.0.7** (1.0.8 escluso: regressione di boot, pin attivo in
  `ci_tooling/check_components.py`; upstream è sceso a 1.0.6, noi restiamo su 1.0.7),
  PatcherSupportPkg **2.0.9** (Universal-Binaries 812.548.608 byte, sha256 `daf61d2…` verificato contro
  lo sha256sum ufficiale), kext nostri più recenti (Lilu 1.7.3, WEG 1.7.2, AppleALC 1.9.9, ABF 2.2.2,
  NVMeFix 1.1.4, BlueToolFixup 2.7.3, CPUFriend 1.3.1, FeatureUnlock 1.1.9, DebugEnhancer 1.1.2,
  CryptexFixup 1.0.6).
- **Nota KDK (2026-11-30)**: il flusso di root patching **controlla già prima il locale**
  (`/Library/Developer/KDKs`: cartella `.kdk` installata, poi backup `.pkg` con ripristino automatico).
  Il `KDK_26.7.3_25G342.pkg` del 27 novembre è stato ripristinato in locale senza rete (2,5 minuti).
  I due difetti reali erano di UI/robustezza, corretti in w6: la finestra annunciava "Downloading…"
  anche quando non scaricava nulla, e il frame veniva distrutto durante il ripristino causando
  `RuntimeError: wrapped C/C++ object of type SysPatchStartFrame has been deleted`.
- **Da upstream**: patchset Tahoe (modern_wireless, modern_audio, non-Metal migliorati), mappe USB per
  macOS 26, kext Wi-Fi Tahoe (AirPortAtheros40/BrcmNIC), icona Liquid Glass, model_array, credits.
- **Nostro lavoro conservato**: downloader a chunk, installer con dir stabile + skip, risoluzione e
  generazione locale di AutoPkg-Assets, `config_schema` version-aware, guardie di build
  (check_components con pin + check_config step 0b), fix packaging (whitelist PrivilegedHelperTool,
  ri-firma post-icone) e gli script USB.
- **Artefatti (2026-11-30)**: `dist/OpenCore-W.app` = **3.0.0+w6**; `/Applications/OpenCore-W.app` =
  3.0.0+w6 (firma ad-hoc verificata); `dist/*.pkg` = 3.0.0+w6 (OpenCore-Patcher 917,4 MB /
  AutoPkg-Assets 917,0 MB / Uninstaller 298 KB); `USB-OCLP-W/` aggiornata (app 3.0.0+w6 + 3 PKG).
- ⏳ **Azioni utente residue**:
  1. Rieseguire `USB-OCLP-W/2-Installa-Automazioni.command` per portare la **copia canonica** (oggi
     **3.0.0+w5**, aggiornata il 28/10) alla **w6**: è quella che le automazioni eseguono in background.
  2. Rigenerare e reinstallare la **EFI interna** con la w6 (oggi la ESP riporta `OCLP-Version 3.0.0+w5`,
     installata il 30/10) per avere la patch IOHID corretta, poi rifare il root patching.
- Installer valido (15,6 GB) in `~/Library/Application Support/OpenCore-W/InstallAssistant.pkg`
  e "Install macOS Sequoia.app" (15 GB) in /Applications (collaudo flash su USB riuscito).

## 3. Stato dell'ambiente (IMPORTANTE — valori verificati)

- **Il venv `.build_venv` (Python 3.14) è ROTTO**: symlink verso
  `/usr/local/opt/python@3.14/bin/python3.14`, Homebrew python@3.14 **rimosso**. NON usarlo.
- **Python valido con TUTTE le dipendenze**: `/usr/local/bin/python3.11`
  (PyInstaller 6.20.0, wx 4.2.5, requests, packaging, py_sip_xnu, pyobjc 12.1, applescript, markdown2, macos-pkg-builder).
- Comandi check consigliati:
  - compilazione: `/usr/local/bin/python3.11 -m compileall -q <dir>`
  - test mirati: python3.11 + stub dei moduli pesanti (pattern importlib, vedi lavori svolti)
  - `packaging` non è installato per 3.11: se serve, aggiungere
    `PYTHONPATH=<ws>/.build_venv/lib/python3.14/site-packages` (packaging è pure-python).
- Build release: `bash rebuild.sh` (**untracked**, non in git) — richiede accesso di sistema
  (`hdiutil` crea payloads.dmg): **step 0 verifica componenti** (nuovo, 2026-09-30) → hdiutil →
  PyInstaller → icone → **ri-firma finale** (l'embed icone dopo la firma rompe il sigillo) →
  step 5 riepilogo componenti.
  - Step 0 usa `ci_tooling/check_components.py` (NUOVO, 2026-09-30): report attuale→ultima
    disponibile per OpenCore/PSP/kext; **applica solo su conferma** (`--yes` non interattivo,
    `--check-only` solo report); offline avvisa e prosegue (exit 0).
  - Skip: `bash rebuild.sh --skip-components` oppure `SKIP_COMPONENT_CHECK=1`.
  - Variabile `PYTHON_BIN` (default `python3.11`), usata per check e PyInstaller.
  - Nota: NON eseguire `rebuild.sh` con `| head` (SIGPIPE interrompe la build); usare `| tail`.
  Output: `dist/OpenCore-W.app` (x86_64, firma ad-hoc). `payloads.dmg` è gitignored.
- App installata: `/Applications/OpenCore-W.app` (**2.5.9**, firma verificata) e copia canonica
  `/Library/Application Support/Dortania/OpenCore-W.app` (**2.5.9**, sincronizzata il 2026-09-12 dallo
  script `USB-OCLP-W/2-Installa-Automazioni.command`). Backup .bak rimossi il 2026-09-04.
  Servizi auto-patch installati e ATTIVI (LaunchAgent auto-patch = running; daemon macos-update,
  os-caching, rsr-monitor presenti). Cache: `~/Library/Application Support/OpenCore-W/InstallAssistant.pkg`
  (15,6 GB, residui .part ripuliti). Cartella di distribuzione `USB-OCLP-W/` aggiornata a 2.5.9.

### 4.8 NON committato — 2.5.8: fix NameError estrazione (2026-09-04)
- Con il path del pkg saltato correttamente, il thread di estrazione crashava:
  `NameError: name 'installer_dir' is not defined` (variabile del metodo download usata in
  _validate_installer). Fix: `self._installer_dir` salvato sull'istanza (righe 330/421).
- Nota flusso: l'estrazione usa `installer -pkg` che installa "Install macOS XX.app" in
  /Applications → poi "Create macOS Installer"/existing la trova li'.

### 4.9 NON committato — 2.5.9: AutoPkg assets locali (fasi 1+2) (2026-09-12)
- **Problema**: il flash ("Create macOS Installer") cerca `AutoPkg-Assets.pkg` su
  `repo_link/releases/download/<ver>/AutoPkg-Assets.pkg` (dortania → 404 per il fork) e il fallback
  nightly.link fallisce → l'asset non veniva installato sul volume di destinazione.
- **Fase 1 (risoluzione locale)** in `gui_macos_installer_flash.py::_auto_package_handler`: ordine
  payloads montati → cache stabile `~/Library/Application Support/OpenCore-W/AutoPkg-Assets.pkg` →
  accanto all'app (`<cartella app>/AutoPkg-Assets.pkg`), con sanity check ≥32 MB.
- **Fase 2 (generazione locale)** in `support/autopkg_assets.py` (NUOVO): `/usr/bin/pkgbuild` con
  staging di app in esecuzione + plist auto-patch + helper permissivo (nuovo
  `payloads/PrivilegedHelperTool/`), layout identico all'AutoPkg-Assets.pkg upstream; il pkg viene
  scritto nella cache e riusato alle volte successive. Solo se entrambe falliscono → rete.
- `_install_installer_pkg()` usa il path risolto (`self._autopkg_pkg_path`).
- Verificato: 11/11 test (priorità candidati, soglia dimensione, pkg reale con pkgbuild e layout
  corretto via `pkgutil --payload-files`, ciclo Fase2→Fase1) + compileall OK.

### 4.10 Committato in dbf0a49 — 2.5.10: componenti aggiornati + check di build (2026-09-30)
- **Check componenti**: nuovo `ci_tooling/check_components.py` (report attuale→ultima, applica solo
  su conferma; `--yes` / `--check-only`; offline avvisa ed esce 0). Integrato come **step 0 di
  `rebuild.sh`** (`--skip-components` / `SKIP_COMPONENT_CHECK=1` per saltare; `PYTHON_BIN` variabile).
- **Componenti applicati**: OpenCore 1.0.8, PSP 1.9.7 (sha256 ufficiale verificato),
  WhateverGreen 1.7.2, AppleALC 1.9.9, AirportBrcmFixup 2.2.2.
- **BUG TROVATO E CORRETTO**: `ci_tooling/build_modules/disk_images.py::_delete_extra_binaries()`
  cancella ogni cartella di `payloads/` fuori da una whitelist — e ha cancellato
  `payloads/PrivilegedHelperTool/` (necessaria alla generazione locale di AutoPkg-Assets, §4.9).
  Aggiunta `"PrivilegedHelperTool"` alla whitelist; helper ripristinato e verifica del payloads.dmg
  ricostruito (helper + OpenCore 1.0.8 + kext 1.7.2 presenti nel bundle).
- **Trappola documentata**: `rebuild.sh | head` interrompe la build (SIGPIPE) — usare `| tail`.
- **Trappola documentata (PSP)**: il download di `Universal-Binaries.dmg` con `curl -LO`
  (disk_images) NON riprende; interrotto → file parziale. Ripresa manuale con `curl -C -` su un
  file ottenuto in precedenza può agganciarsi a byte non validi: **riscaricare da zero e verificare
  sempre lo sha256** (`sha256sum.txt` della release PSP).
- **⚠️ TRAPPOLA IMPORTANTE (2026-09-30)**: `AutoPkg-Assets.pkg` NON va mai installato a mano su un
  sistema in uso: il suo **postinstall avvia il root patching e RIAVVIA il Mac**
  (`ci_tooling/build_modules/package_scripts.py:418` → "Set UID, create alias, start patching, and
  reboot."). Su questo Mac l'installazione manuale (fatta dallo script, ora corretto) ha causato un
  riavvio alle 13:49 con il patching rifiutato per "Root volume dirty".
  `USB-OCLP-W/2-Installa-Automazioni.command` è stato RISCRITTO: sincronizza l'app canonica e copia
  i plist dei servizi (caricati al prossimo riavvio) senza installare il pkg, senza patching e senza
  riavvio. Il pkg generato localmente da `autopkg_assets.build_locally()` (pkgbuild) non include il
  postinstall upstream: se serve la parità col flusso post-aggiornamento, aggiungere
  `GenerateScripts().postinstall_autopkg()` come script del pkg (TODO, non implementato).

### 4.11 Committato in c70e902 — 2.5.11: fix BLOCCANTE del boot con OpenCore 1.0.8 (2026-09-30)
- **Sintomo**: dopo aver aggiornato l'EFI di questo MacBookPro9,2 con la build **2.5.10**
  (OpenCore 1.0.8), all'avvio la macchina si fermava; due **kernel panic**
  (`Kernel-2026-09-30-162404.panic`, `-163704.panic`) con backtrace
  `com.apple.driver.usb.IOUSBHostHIDDevice::start` + `AppleUSBTCKeyboard::start` e
  `SMC shutdown cause: 3` (spegnimento forzato).
- **Causa radice (evidenza)**: `ocvalidate` **1.0.8** sulla config del fork →
  **13 × "OCS: Missing key HideVerbose, context <Drivers>" → "Serialisation returns 13 errors!"**;
  con `ocvalidate` 1.0.7 → 1 solo avviso. OpenCore 1.0.8 ha reso obbligatoria la chiave
  `HideVerbose` in ogni voce di `UEFI/Drivers`: la config del fork nasce per la 1.0.7 →
  il bootloader non deserializza la configurazione e l'avvio si interrompe.
- **Fix**: `efi_builder/build.py::_upgrade_config_schema()` (chiamata subito dopo il load della
  config) aggiunge `HideVerbose=false` a tutte le voci driver. Verificato: config normalizzata →
  `ocvalidate` 1.0.8 pulito (resta solo l'avviso benigno `RequestBootVarRouting`, identico alla 1.0.7).
- **LEZIONE / REGOLA**: ogni volta che si aggiorna OpenCore, **validare la config con l'`ocvalidate`
  della nuova versione** prima di spedire. (TODO proposto: aggiungere questo check a `rebuild.sh`.)
- **Problema latente — RETTIFICA**: la config contiene `USB-Map.kext` e `USB-Map-Tahoe.kext`
  (`Enabled=false` nella template) e **i file NON servono nei payloads**: vengono **generati al build**
  da `efi_builder/misc.py::_usb_handling()` a partire da
  `payloads/Kexts/Plists/AppleUSBMaps/Info.plist` e `Info-Tahoe.plist` (presenti).
  Per MacBookPro9,2 (in `model_array.Missing_USB_Map_Ventura`) le voci vengono **abilitate**
  automaticamente → quindi l'EFI inietta una mappa USB. La nota precedente ("voci pendenti da
  rimuovere") era SBAGLIATA. Conseguenza: la mappa USB generata è una **seconda ipotesi** per il
  panic USB HID (vedi §4.11), da verificare con il test da USB.

### 4.12 Committato in 4e7ea6d — 2.5.12: guardia di build sulla config (2026-09-30)
- **Proposta 1 eseguita**: nuovo `ci_tooling/check_config.py` che adegua la config con lo stesso
  modulo del builder e la valida con l'`ocvalidate` incluso; **fallisce** (exit 1) sui problemi reali,
  ignora l'avviso model-dependent `RequestBootVarRouting`. Flag `--no-schema-upgrade` per test di controllo.
- Nuovo modulo condiviso `opencore_legacy_patcher/efi_builder/config_schema.py`
  (`upgrade_config_schema`), usato da `build.py` e dal checker (prima la logica era inline in build.py).
- `rebuild.sh`: **step 0b** di validazione (blocca la build; salta con `--skip-config-check` /
  `SKIP_CONFIG_CHECK=1`).
- **Verificato**: (a) config normale → exit 0; (b) `--no-schema-upgrade` → exit 1 con i 14 problemi
  (prova che la guardia avrebbe intercettato il bug della 2.5.10); (c) nel bundle 2.5.12 è presente
  `efi_builder.config_schema`.

### 4.13 Committato in c3ef7e9 — 2.5.13: OpenCore 1.0.8 è una REGRESSIONE di boot (2026-09-30)
- **Sintomo**: EFI costruita con OpenCore **1.0.8** (2.5.10 e 2.5.12) → boot bloccato con kernel panic
  (`Kernel-…-162404/163704/173300.panic`): page fault con salto a indirizzo **page-aligned non mappato**
  da `IOUSBHostHIDDevice::start` → `AppleUSBTCKeyboard::start`, ~3 s dopo l'avvio; spegnimento forzato
  (`SMC shutdown cause: 3`). Con EFI costruita con OpenCore **1.0.7** (2.5.9) la macchina avvia.
- **Indagine (evidenze)**: (1) `ocvalidate` 1.0.8 → 13 errori di schema, corretti aggiungendo
  `HideVerbose` (§4.11) — **ma il boot restava bloccato**; (2) i **template `config.plist` delle app
  2.5.9 e 2.5.12 sono byte-identici** (verificato montando i rispettivi `payloads.dmg`); (3) la lista
  kext iniettati è identica tranne `AirportBrcmFixup 2.2.1→2.2.2`; (4) il confronto della config con i
  **Sample.plist ufficiali** 1.0.7/1.0.8 mostra come unica chiave nuova `HideVerbose` → nessuna
  differenza semantica di quirk. Conclusione: la variabile è OpenCore 1.0.8 (combinazione mai validata
  da upstream: OCLP Dortania è ferma a 2.4.1 con OpenCore ~1.0.4-1.0.5).
- **Fix**: payloads OpenCore ripristinati a 1.0.7 (`git checkout 7085374 -- payloads/OpenCore/`) e
  `opencore_version = "1.0.7"`. `config_schema.upgrade_config_schema` e' ora **version-aware**
  (HideVerbose solo da 1.0.8 in poi). `check_components.py` blocca OpenCore > 1.0.7.
- **Da fare (follow-up)**: capire la causa esatta con 1.0.8 (test da USB e, se confermato,
  segnalazione a Dortania/Acidanthera); nel frattempo 1.0.8 resta escluso.

### 4.14 Consolidamento 2.5.13 (2026-09-30)
- Verifiche eseguite: repo con solo `install-opencore-w.sh` modificato (permessi) e untracked concordati;
  app installata, app su USB e i 3 PKG tutti **2.5.13** con **OpenCore 1.0.7**; firma app valida;
  step 0 (componenti) e step 0b (config) verdi.
- **Difetto trovato e corretto in consolidamento**: la logica del pin OpenCore era invertita
  (mostrava 1.0.8 come aggiornabile). Corretta in `ci_tooling/check_components.py` (commit 66bc019,
  senza bump di versione: è solo tooling, il binario dell'app non cambia).
- **Analisi OpenCore 1.0.8 (approfondita)**: la documentazione ufficiale differisce per sole 9 righe
  (versione, icona OpticalDrive, `HideVerbose`) → nessun cambiamento di quirk; i 50 commit tra 1.0.7 e
  1.0.8 toccano soprattutto `OcAppleKernelLib` (prelink, **chained-fixup pointer-format**, fix di
  memory corruption) → coerente col panic (salto a indirizzo page-aligned non mappato in un kext
  iniettato del percorso USB HID). Nessuna issue pubblica trovata. Non correggibile via configurazione.

- **Analisi OpenCore 1.0.8 (approfondita)**: la documentazione ufficiale differisce per sole 9 righe
  (versione, icona OpticalDrive, `HideVerbose`) → nessun cambiamento di quirk; i 50 commit tra 1.0.7 e
  1.0.8 toccano soprattutto `OcAppleKernelLib` (prelink, **chained-fixup pointer-format**, fix di
  memory corruption) → coerente col panic (salto a indirizzo page-aligned non mappato in un kext
  iniettato del percorso USB HID). Nessuna issue pubblica trovata. Non correggibile via configurazione.
- **Secondo difetto trovato in consolidamento (automazioni rotte)**: la copia canonica
  `/Library/Application Support/Dortania/OpenCore-W.app` era un **symlink auto-referenziale**
  (`-> //Library/Application Support/Dortania/OpenCore-W.app`) → le automazioni non possono eseguire
  l'app. **Causa**: il pkg installa `/Applications/OpenCore-W.app` come **symlink** verso la copia
  canonica; il vecchio `USB-OCLP-W/2-Installa-Automazioni.command` copiava da `/Applications` con
  `cp -R` → replicava il symlink al posto dell'app. **Fix**: script riscritto — copia dall'app REALE
  presente nella propria cartella con `ditto`, rifiuta sorgenti symlink, e ripara la copia canonica
  (rm del link + copia reale). Istruzioni aggiornate. Il pkg non va rigenerato (la sua logica di
  alias è corretta).
- ⏳ **Azione utente per riparare la copia canonica** (richiede password admin, l'agente non ha sudo):
  rilanciare il nuovo `2-Installa-Automazioni.command` (che la ricrea) **oppure** reinstallare
  `OpenCore-Patcher.pkg`.

- ⏳ **Azione utente per riparare la copia canonica** (richiede password admin, l'agente non ha sudo):
  rilanciare il nuovo `2-Installa-Automazioni.command` (che la ricrea) **oppure** reinstallare
  `OpenCore-Patcher.pkg`.
  - **2026-09-30, primo tentativo utente**: lo script si è fermato su `sudo: /usr/bin/chown: command
    not found` — su macOS `chown` sta in **/usr/sbin** (e `ls` in /bin, non /usr/bin). Errore mio,
    corretto nello script (verificati tutti i percorsi assoluti usati). La copia canonica era già stata
    ricreata da `sudo ditto` prima dell'errore → **dir reale 2.5.13, 734 MB, eseguibile presente**: le
    automazioni torneranno a funzionare al prossimo riavvio.
  - **Residuo**: la copia canonica è `andrerizzo:staff` invece di `root:wheel`. Dato che il LaunchDaemon
    la esegue come root, è consigliabile normalizzare l'ownership (il nuovo script lo fa con
    `/usr/sbin/chown -R root:wheel`) per evitare un potenziale escalation locale.

### 4.15 Rebase su Dortania 3.0.0-rc.2 → 3.0.0+w1 (2026-10-06)
- **Merge** (commit `8522c9e`, branch `oclpw-3.0`): codice upstream 3.0.0-rc.2 (Tahoe, wireless e
  non-Metal migliorati, mappe USB 26, icona Liquid Glass) + tutto il lavoro custom del fork.
- **Completamenti fatti oggi**: PSP **2.0.1** scaricato e verificato (sha256 ufficiale) e messo al posto
  della 1.9.7 → era l'unico payload mancante del rebase; app ricompilata (3.0.0+w1), 3 PKG rigenerati,
  `/Applications` e `USB-OCLP-W/` aggiornati.
- **Verifiche**: `compileall` OK; nessun marcatore di conflitto; guardia config verde per OpenCore 1.0.7;
  guardia componenti con **pin 1.0.8 attivo** e PSP 2.0.1 allineata; **build EFI reale per MacBookPro9,2
  completata** con `Validating generated config` (nessun kext/driver mancante → payloads/config coerenti);
  app avviabile (`--validate`); Universal-Binaries 775 MB dentro il bundle.
- **Nota operativa**: i test CLI su copie in /tmp del bundle falliscono (`_internal/Python`) mentre l'esecuzione
  in place funziona — il bundle usa symlink interni; usare `ditto` (non `cp -R`) e preferire l'esecuzione in place.

### 4.16 Fix panic di arresto su macOS Tahoe → 3.0.0+w2 (2026-10-07)
- **Sintomo utente**: da quando è su **macOS 26.7.1 (Tahoe)**, riavvio e spegnimento non completano:
  il Mac resta appeso, serve il tasto di spegnimento, e al boot successivo compare "non spento correttamente".
- **Diagnosi (evidenze)**: `pmset -g log` mostra ripetuti `SMC shutdown cause: 3: Power button pressed for > 4 sec`;
  in `/Library/Logs/DiagnosticReports` ci sono **5 kernel panic il 2026-10-07** (11:17, 18:04, 18:46, 19:17, 20:24),
  tutti con la stessa firma: `IOHIDFamily: IOHIDDevice::didTerminate + 0x1e`, page fault con `RAX=0`
  (dereferenziazione di NULL a offset 0x48) durante la **terminazione dei servizi** allo shutdown.
  → un kext iniettato che lavora sullo stack **HID/USB** è incompatibile con macOS 26.
- **Correlazione con i payload**: OCLP inietta, per questo modello, `AppleUSBMultitouch.kext` (asset 2022 con
  personality `AppleUSBMultitouchHIDEventDriver`, provider `IOHIDInterface`) e `AppleUSBTopCase.kext`
  (PlugIns `AppleUSBTCKeyboard/TCButtons/TCKeyEventDriver` — gli stessi del panic di boot di settembre),
  oltre alla **USB-Map** generata da `payloads/Kexts/Plists/AppleUSBMaps/Info-Tahoe.plist`.
- **Fix applicato**: upstream ha pubblicato **due commit dopo la rc.2** proprio su quest'area, che il nostro
  rebase non includeva:
  - `e5af65f` "Stop removing MaxKernel from the Pre-Tahoe USB map" → `efi_builder/misc.py`
  - `6552331` "Add legacy properties to USB Map" → `payloads/Kexts/Plists/AppleUSBMaps/Info-Tahoe.plist`
    (mappa Tahoe da 273.598 → **342.130 byte**, +68 KB di proprietà legacy)
  Cherry-pick sul branch (`b1c2953`, `5d2d643`) + bump **3.0.0+w2** (`628fce7`); app/PKG/chiavetta rigenerati;
  verificato che la mappa aggiornata sia **dentro** il `payloads.dmg` dell'app costruita.
- **Da testare (utente)**: rigenerare la EFI con la 3.0.0+w2 e provare **spegnimento e riavvio**.
  Consigliato il test da USB prima del disco interno (il map iniettato viene dall'EFI).
- **Fallback se il panic persiste**: disattivare l'iniezione di `AppleUSBMultitouch`/`AppleUSBTopCase` su macOS 26
  (controindicazione: trackpad/tastiera interna potrebbero degradare) — da preparare come variante, previo ok utente.

### 4.17 RISOLTO in 3.0.0+w3 — panic HID su macOS 26 (Tahoe): spegnimento/riavvio
- **Stato**: **chiuso** (2026-10-08). Diagnosi iniziale qui sotto; la correzione è arrivata da upstream.
- **Fix upstream** (release **3.0.0-rc.3**, 8 ottobre, commit `d147e58` "Fix the AppleUSBTopCase-related panic"):
  nuova **patch kernel** `IOHIDFamily USB topcase panic` in `payloads/Config/config.plist` —
  `Identifier: com.apple.iokit.IOHIDFamily`, `Base: __ZN11IOHIDDevice12didTerminateEP9IOServicejPb`,
  `MinKernel: 25.0.0`, `Replace: b8 01 00 00 00 c3` (= `mov eax,1; ret`) — **abilitata dal builder**
  (`efi_builder/misc.py`, `_topcase_handling`) per i modelli con trackpad, quindi anche MacBookPro9,2.
  Effetto: `didTerminate` ritorna subito su macOS 26 senza entrare nel percorso che va in null-deref;
  **i kext AppleUSBTopCase/AppleUSBMultitouch restano iniettati → tastiera e trackpad NON vengono toccati**.
- **Integrato in 3.0.0+w3** con altri 4 commit upstream: `dd681ac` (web driver patchset),
  `b8ae03e` (Skylake su Tahoe), `46afb9d` (PSP **2.0.2**, Universal-Binaries 779.726.848 byte,
  sha256 `edd4fabc…` verificato), `238a876` (credits). Unico conflitto: `constants.py` (nostra versione +
  PSP upstream) → risolto tenendo `patcher_version = "3.0.0+w3"` e `patcher_support_pkg_version = "2.0.2"`.
- **Verifica fatta**: build EFI per MacBookPro9,2 (da sorgente, `Build-Folder/OpenCore-Build`) →
  la voce di patch risulta **`Enabled: True`**, `MinKernel 25.0.0`, `Replace b801000000c3`, con
  `AppleUSBMultitouch.kext`/`AppleUSBTopCase.kext`/`USB-Map(-Tahoe).kext` ancora presenti nell'EFI.
- **Nota**: la EFI di giugno in `Build-Folder/` (gitignored) è stata sostituita da questa build di test.
- **Diagnosi storica (per riferimento)**: panic `IOHIDDevice::didTerminate + 0x1e` durante la terminazione
  dei servizi allo shutdown (RAX=0, CR2=0x48), su macOS 26.7.1 (25G241); macOS 26 non contiene più
  `AppleUSBTopCase.kext`/`AppleUSBMultitouch.kext`, quindi i kext iniettati sono necessari e non
  disattivabili; la mappa USB della w2 non risolveva.

### 4.18 Committato in b9c70c3 — 3.0.0+w4: aggiornamenti upstream del 9-11 ottobre (2026-10-15)
- **Integrato**:
  - `8da3856` "Fix the MacBookPro13,3 black screen on Tahoe" → `_resolve_gcn_skylake_metal_drivers()` in
    `patchsets/hardware/base.py` + aggiornamenti a `amd_legacy_gcn.py`, `amd_polaris.py`, `intel_skylake.py`
  - `1d0dc5c` "Update icon" (Assets.car, OC-Patcher.icns)
  - PSP **2.0.3** (Universal-Binaries 790.749.184 byte, sha256 `cf2a80de…` verificato) — richiesto dal
    fix grafico (risorse `12.5-GCN-SKL-*`)
- **Non adottato**: `a4b6a2e` "Update Kexts and OpenCore" → per noi sarebbe un **downgrade** (upstream
  allinea ai kext 1.7.2/1.7.1/2.2.1/… mentre noi abbiamo quelli CI più recenti, es. Lilu 1.7.3, WEG 1.7.2,
  ABF 2.2.2) e resta su OpenCore **1.0.5** mentre noi usiamo **1.0.7** (verificato) con 1.0.8 escluso.
- **Verifiche**: `compileall` OK; nessun conflitto residuo (unico conflitto su `constants.py` risolto
  tenendo la nostra versione + PSP upstream 2.0.3); app/PKG/chiavetta ricostruiti e versione confermata.

### 4.19 Committato in 123ed7c — 3.0.0+w5: merge upstream main 26-28 ottobre (2026-10-28)
- **Strategia**: merge unico di `dortania/main` (`e2107e0`) invece di 29 cherry-pick. La merge base
  reale è `d622cd5`, quindi il merge ha riportato 39 commit (inclusi quelli già cherry-pickati a mano:
  `a4b6a2e` "Update Kexts and OpenCore" è stato neutralizzato in fase di risoluzione). Delta: 175 file.
- **Conflitti risolti (3)**:
  - `opencore_legacy_patcher/constants.py` (3 blocchi) → tenuto sempre il nostro lato: versione
    `3.0.0+w5`, OpenCore **1.0.7**, kext CI (Lilu 1.7.3, WEG 1.7.2, AppleALC 1.9.9, ABF 2.2.2,
    NVMeFix 1.1.4, FeatureUnlock 1.1.9, DebugEnhancer 1.1.2, CPUFriend 1.3.1, BlueToolFixup 2.7.3,
    CryptexFixup 1.0.6); **adottato PSP 2.0.5**.
  - `payloads/Config/config.plist` (1 blocco) → aggiunta upstream della patch kernel
    `Fix CPU startup ordering` (default `Enabled=false`, attivata solo per MacPro3,1/Xserve2,1),
    mantenendo le nostre personalizzazioni (`EnableJumpstart=false`, driver `apfs_aligned.efi`,
    patch `IOHIDFamily USB topcase panic`).
  - `payloads/Kexts/Plists/AppleUSBMaps/Info-Tahoe.plist` (modify/delete) → **rimossa** la vecchia
    cartella `AppleUSBMaps`: upstream l'ha sostituita con `payloads/Kexts/Plists/USBMaps/<Modello>.plist`
    (88 mappe) + template `Plists/USB-Map.kext`, introdotti dal refactor `1d4485b`
    (`efi_builder/usb_map.py`, `BuildUSBMap`; costanti `usb_maps_path` / `usb_map_template_path`
    al posto di `map_kext_folder*`). La nostra modifica su `Info-Tahoe.plist` era a sua volta una
    cherry-pick upstream (`6552331`), quindi superata.
- **Upstream integrato (funzionale)**: nuovi patchset (GMA X3100 `436ded0f`, non-metal `828e3124`,
  ASPP/AGPM `253bf7a8`, screen saver non-metal `71036963`), enumerazione PCI pre-El Capitan
  (`7eae823f`), rework `_validation_check_repatching_not_possible` (`e2107e05`), refactor gestione
  USB map (`1d4485bb`), fix panic dual-CPU MacPro3,1/Xserve2,1 (`5e311e35`), reintroduzione MacBook4,1
  (`ad5b5df7`), fix ocvalidate (`7633cf57`), `Unblock Navi` (`5196c1e2`), CPUFriend info (`da9cb53d`),
  kext nuovi (`c3499ab`, `AirPortAtheros40-Tahoe` 1.0.0→1.0.1).
- **Non adottato**: `3096fa91` "Downgrade OpenCore to 1.0.6" (restiamo su 1.0.7, pin attivo);
  `3d22da66` AppleALC 1.6.3-Jazzzny (restiamo su AppleALC 1.9.9 dal canale CI: sul MacBookPro9,2
  l'audio passa dal root patch AppleHDA, non dall'iniezione EFI); kext upstream più vecchi dei nostri.
- **PSP 2.0.5**: Universal-Binaries scaricato (853.972.480 byte, ~3,6 MB/s a blocchi) e verificato
  contro `sha256sum.txt` ufficiale (`1c290781bc726759ff37a110ffcb7182a6c6fd3d8ebce112d134d482c8de52a3`, MATCH).
- **Verifiche**: `compileall` OK; `ci_tooling/check_config.py` → "Config valida per OpenCore 1.0.7";
  smoke test funzionale con `BuildOpenCore('MacBookPro9,2')` → EFI generata con 25 kext
  (incluse `USB-Map.kext` e `USB-Map-Tahoe.kext` dalla nuova struttura), patch `IOHIDFamily USB topcase
  panic` `Enabled=True`, `Fix CPU startup ordering` assente per il nostro modello (corretto),
  `OpenCore-Version 1.0.7 - RELEASE`, `Build-Version 3.0.0+w5`.
- **Artefatti**: `bash rebuild.sh --skip-components` completato (payloads.dmg, PyInstaller, 13 icone,
  ri-firma ad-hoc verificata); PKG rigenerati uno alla volta con `tmp_mkpkg.py`
  (installer/autopkg/uninstaller, payload OK); copie aggiornate in `/Applications/OpenCore-W.app` e
  `USB-OCLP-W/` (entrambe 3.0.0+w5).
- **Nota**: `rebuild.sh` è stato lanciato con `--skip-components` perché il controllo rete va in timeout
  e perché PSP era già stato aggiornato a mano in modo verificato.

### 4.20 Committato in 1f6a7f9 — 3.0.0+w6: merge upstream 7-29 novembre + fix flusso KDK (2026-11-30)
- **Strategia**: merge unico di `dortania/main` (`b36abba`, 14 commit). Un solo conflitto,
  `constants.py`, risolto tenendo i nostri pin (OpenCore 1.0.7, kext CI, AppleALC 1.9.9) e adottando
  **PSP 2.0.9**; versione `3.0.0+w6`. Tag di sicurezza `pre-w6-merge` (`6bf5b0f`).
- **Upstream integrato**: correzioni della patch IOHIDFamily (`2d1b3fe`, `b7a0e07` — ora Find/Replace
  espliciti con `Count=1` e `Find` di 112 byte), patchset Metal 3802 ridotto (`b18b200`) con
  aggiornamenti a `tahoe_graphics`, `intel_ivy_bridge`, `intel_haswell`, `intel_broadwell`,
  `nvidia_kepler`, `amd_legacy_gcn`, wireless legacy/modern; rework `unpatch_required` (`145514a`);
  unpatch forzato 3802 (`afe8325`); etichetta EFI OCLP nel bootpicker (`fc45c41`); risorse OpenCanopy
  nuove; rimozione codice TUI (`bbcdea9`).
- **Fix nostro (gui_sys_patch_start.py)**:
  - `_kdk_download()`: prima di qualsiasi UI costruisce l'oggetto KDK, che verifica in ordine
    `/Library/Developer/KDKs` (cartella `.kdk` valida) e i backup `.pkg` (con ripristino). Se il KDK
    è soddisfatto in locale la finestra viene chiusa subito e **non si mostra più il testo
    "Downloading Kernel Debug Kit"** né si contatta la rete; le etichette di download compaiono solo
    quando serve davvero scaricare.
  - `start_root_patching()`: `_generate_modal` protetto da `RuntimeError`, perché durante il ripristino
    del KDK da backup (minuti) la finestra può essere distrutta e il patcher andava in crash con
    `wrapped C/C++ object of type SysPatchStartFrame has been deleted` (visto nel log del 30/11 18:37).
- **PSP 2.0.9**: Universal-Binaries 812.548.608 byte, sha256
  `daf61d26539b074c8e0478b564b964eca76d580f685ec0bb5e14ed6ed1b28897` (MATCH con `sha256sum.txt`).
- **Verifiche**: `compileall` OK; `check_config` → "Config valida per OpenCore 1.0.7"; smoke test
  `BuildOpenCore('MacBookPro9,2')` → EFI con 25 kext, patch IOHID `Enabled=True Count=1 Find=112 byte`,
  `Build-Version 3.0.0+w6`, `OpenCore-Version 1.0.7 - RELEASE`; `rebuild.sh --skip-components`
  completato con firma verificata; 3 PKG rigenerati; `/Applications` e `USB-OCLP-W` aggiornate a w6.
- **Resta all'utente**: rieseguire `USB-OCLP-W/2-Installa-Automazioni.command` per allineare la copia
  canonica `/Library/Application Support/Dortania/OpenCore-W.app` (root:wheel) e poi rigenerare/reinstallare
  la EFI e rifare il root patch per verificare la patch IOHID corretta.

### 4.21 Committato in e1f7e5d — 3.0.0+w7: patch kernel verificabili + fallback HID (2026-12-01)
- **Problema di fondo**: una patch OpenCore con `Find`/`Mask` che non combacia **non dà errore**, viene
  saltata in silenzio. Se capita alla patch `IOHIDFamily USB topcase panic`, la protezione dal panic del
  topcase sparisce senza alcun segnale — e ce ne si accorge solo dal comportamento (Mac che non si spegne).
- **Correzione importante di una diagnosi precedente**: il pattern di 112 byte della patch precisa
  **È presente** nel kernel di 26.7.3 (25G342): 1 occorrenza, cercata rispettando la maschera. La verifica
  negativa riportata il 1/12 era stata fatta sulla kernel collection della **BaseSystem della chiavetta**
  (che contiene un `IOHIDFamily` diverso, senza quel codice), non su quella del sistema installato.
  Lezione: le due kernel collection non sono intercambiabili per validare una patch.
- **Nuovo modulo `opencore_legacy_patcher/support/kernel_patch_check.py`**:
  - `KernelPatchProbe.pattern_count(find, mask)` — conteggio con semantica OpenCore (bit mask 0 = wildcard),
    ancoraggio sui byte a maschera `0xFF` per evitare scansioni byte-per-byte di 60+ MB;
  - `symbol_present(symbol)` — ricerca del nome simbolo nelle collezioni;
  - `iohid_topcase_variant(config)` — restituisce `precise` / `symbol` / `unavailable`.
- **`payloads/Config/config.plist`**: aggiunta la voce `IOHIDFamily USB topcase panic (symbol)`
  (`Base` didTerminate, `Count=0`, `Find` vuoto, `Replace` `b8 01 00 00 00 c3`), la variante tollerante
  alle versioni usata da w3 a w5, disabilitata per default.
- **`efi_builder/misc.py`**: nuovo `_enable_iohid_topcase_patch()` che abilita **esattamente una** delle due
  varianti e disabilita l'altra; i tre punti che prima abilitavano direttamente la patch (probe on-device,
  fallback predefinito CPU < Skylake, MacBook4,1/MacBook5,2) ora lo chiamano.
- **Gate di build**: `ci_tooling/check_kernel_patches.py` + step **0c** in `rebuild.sh`
  (`--skip-kernel-check`). Stampa occorrenze del pattern, presenza del simbolo e variante che verrà usata.
- **Verifiche**: `compileall` OK; `check_config` → "Config valida per OpenCore 1.0.7";
  `check_kernel_patches` → 1 occorrenza, simbolo presente, variante precisa; smoke test EFI MacBookPro9,2
  → **una sola** variante abilitata (`IOHIDFamily USB topcase panic`, Count=1, Find=112); test forzato del
  ramo fallback → abilita `(symbol)` con `Replace b801000000c3`; `rebuild.sh` completato con step 0c e firma
  verificata; 3 PKG rigenerati; `/Applications` e `USB-OCLP-W` aggiornate a w7.
- **Nota su `2c2ae97`** (committato ma non ancora rilasciato prima di w7, ora incluso): fallback locale del
  KDK nella creazione della USB (`_kdk_chainload` cerca `.pkg`, poi DMG in `~/Downloads`/`~/Desktop`/
  `~/Documents`, poi ricostruisce da KDK installato, e solo alla fine scarica).

### 4.22 Committato in 85d6372 + cd114e3 — 3.0.0+w8: upstream 29 nov-25 dic + fix BridgePatcher (2026-12-26)
- **Merge upstream** (`9970665`, 17 commit). Conflitti risolti: `constants.py` (nostri pin + PSP 2.0.14,
  kext Wi-Fi aggiornati, versione w8) e `efi_builder/firmware.py` (preso upstream: **rimosso l'APFS
  workaround**, `EnableJumpstart=true` e nessun `apfs_aligned.efi`).
- **Upstream integrato**: `567d436` Wi-Fi rootless + demone di coesistenza (`LegacyWiFiCompat.kext`),
  `cb6fe32` disklabel non fatale, `4eb141c` coesistenza 3802/31001, `04df2cb` split Legacy GCN,
  `12b0ed4` Broadwell, `bd26e6b` Haswell, `410815b` validazione meno severa, `24e4895` rimozione APFS
  workaround, `f937492` servizi online T1. **Non adottati**: `af9e4a8` nuovo audio (revertito da
  `bad5dfe`), OpenCore 1.0.6.
- **PSP 2.0.14**: Universal-Binaries 903.526.912 byte, sha256
  `27e22873e97628a61b0eccf90bc60b7678df5dccfb46e0e101a90e04e17adbdd` (MATCH con `sha256sum.txt`).
- **Port mirato da BridgePatcher** (solo la parte non T2):
  - `support/reroute_payloads.py`: retry del mount con attese 2,4,6,8,10 s; pulizia di mount parziali,
    overlay e temp dir in caso di fallimento; `payloads_in_app_bundle()`, `payloads_ready()`,
    `wait_for_payloads()`; `_unmount_active_dmgs()` protetto da output hdiutil non valido
  - `sys_patch/auto_patcher/start.py`: attende i payload (max 30 s) e in caso negativo interrompe
  - `support/kdk_handler.py`: `_kdk_supported_version()` rifiuta i KDK per macOS 27+ (usa la major
    della versione, perché `os_to_kernel()` mappa ancora macOS 26 su kernel 35)
  - `sucatalog/products_appledb.py`: `_parse_post_date()` tollera data mancante o corrotta
  - `wx_gui/gui_macos_installer_download.py`: lista invertita (più recente in cima), preselezione,
    `PostDate` None → "Unknown", `setlocale` protetto
  - `wx_gui/gui_macos_installer_flash.py`: niente dialoghi dal thread worker, sleep ripristinato in
    `finally`, messaggio d'errore mostrato dal chiamante
  - **non portato**: fix TCC "Operation not permitted", legato alla loro migrazione dell'helper a XPC
    LaunchDaemon (assente nel nostro fork)
- **Verifiche**: `compileall`; `check_config`; `check_kernel_patches`; test delle guardie payload
  (sorgente + caso simulato nel bundle), guardia KDK (26.7.3 passa, 27.0/27.5 rifiutati),
  `_parse_post_date`; smoke EFI MacBookPro9,2 → 26 kext con `LegacyWiFiCompat`, nessun `apfs_aligned`,
  `EnableJumpstart=true`, patch IOHID precisa; build completa (hdiutil 14 s, PyInstaller 73 s, icone,
  firma OK); 3 PKG rigenerati; `/Applications` e `USB-OCLP-W` a w8; test sul binario: monta payload,
  patch precisa, EFI costruita, nessun errore nel log.
- **Nota operativa**: `rebuild.sh` completo supera il limite di 120 s del foreground → eseguire i passi
  separatamente (hdiutil, PyInstaller, icone+firma) oppure in background senza aspettarlo nella stessa shell.

### 4.23 — 3.0.0+w9: "Build and Install OpenCore" non faceva nulla (2026-12-26)
- **Sintomo**: dalla GUI, cliccando Build and Install OpenCore la finestra si apriva ma la build non
  partiva; nel log l'ultima riga era "Initializing Build Frame", nessuna riga "Mounted payloads.dmg".
- **Causa**: `_unmount_active_dmgs(unmount_all_active=False)` stacca solo le immagini il cui
  `shadow-path` contiene la directory temporanea **corrente**, che a inizio avvio è nuova e non
  corrisponde a nulla: le immagini `payloads.dmg` rimaste agganciate da sessioni precedenti non
  venivano mai rimosse. Un `hdiutil attach` su un'immagine già agganciata **resta appeso** (verificato:
  processo fermo 35 s, figlio `diskimages-helper` in attesa). Il thread di scompattamento non
  terminava mai, `PayloadMount.is_unpack_finished()` restava in attesa e la build non partiva.
- **Fix** (`support/reroute_payloads.py`):
  - `_detach_stale_payload_images()`: stacca a forza ogni `payloads.dmg` agganciato, prima del mount
    e prima di ogni tentativo di retry
  - `PAYLOADS_MOUNT_TIMEOUT = 90`: l'attach ha un timeout, un hdiutil appeso non congela più l'app
  - il mount è valido solo se dopo l'attach esiste `payloads/Kexts` (prima si fidava del solo
    returncode)
- **Verifiche**: riprodotto il blocco (hdiutil appeso), ripulito a mano e confermato il mount;
  creato un aggancio sporco e lanciata l'app → log `Detaching stale payloads.dmg at /dev/disk4`
  seguito da `Mounted payloads.dmg`; `compileall`, `check_config`, `check_kernel_patches`; rebuild
  PyInstaller + icone + firma; 3 PKG rigenerati; `/Applications` e `USB-OCLP-W` a w9.
- **Nota**: le sessioni chiuse con `pkill`/chiusura forzata non eseguono `atexit`, quindi lasciano
  l'immagine agganciata — da ora è la sessione successiva a ripulirla all'avvio.

## 4. Modifiche implementate

### 4.1 Dal fork (commit 1–11, giugno 2026) — supporto Tahoe
- `datasets/os_data.py`: identico a upstream — `tahoe = 25` (già presente in vanilla main).
- `constants.py`: versione 2.5.1→2.5.2; **OpenCore 1.0.7**; kext dal canale CI Dortania
  (Lilu 1.7.3, WhateverGreen 1.7.1, AppleALC 1.9.8, BlueToolFixup 2.7.3, NVMeFix 1.1.4,
  CryptexFixup 1.0.6, FeatureUnlock 1.1.9, DebugEnhancer 1.1.2, CPUFriend 1.3.1,
  RestrictEvents 1.1.7, AirPortBrcmFixup 2.2.1); PSP ufficiale 1.9.6;
  costante `OCLP_NVRAM_UUID`; helper `map_kext_folder_tahoe`, `sequoia_apfs_driver_path`;
  icone Tahoe. **Attenzione**: gli zip DEBUG in `payloads/Kexts/Acidanthera/` sono residui
  incoerenti (vecchi o mancanti) — inerti per build release.
- `sys_patch/patchsets/hardware/misc/modern_audio.py`: patchset Modern Audio (nuovo nel fork).
- `sys_patch/patchsets/detect.py`: import ModernAudio, `_max_os = tahoe`.
- `sucatalog/products.py` (+constants): default e `max_install_assistant` = **TAHOE**
  (upstream è ancora SEQUOIA).
- `payloads/Config/config.plist`: `EnableJumpstart=false`, driver `apfs_aligned.efi`,
  USB-Map.kext `MaxKernel 24.99.99` + **USB-Map-Tahoe.kext** `MinKernel 25.0.0`.
  Nota: `PickerVariant = Acidanthera\GoldenGate` è SOLO il tema del Picker OpenCore — NON macOS 27.
- `efi_builder/build.py`: BlessOverride condizionale per OpenCore ≥1.0.7;
  serializzazione plist al posto di pickle; uso `OCLP_NVRAM_UUID`.
- Guardie anti-crash: `efi_builder/firmware.py` (file-esists per `sequoia_apfs_driver_path`),
  guardia in `_strip_usb_map()` per file mancanti.
- `Tahoe.icns` placeholder (copia di Sequoia.icns).
- `ci_tooling/build_modules/version_check.py` (**non esiste upstream**): tooling dell'utente
  in italiano — `check_kexts()` aggiorna kext dal catalogo `dortania/build-repo` (canale CI),
  `check_psp()` per PatcherSupportPkg. Logica: se la versione locale è già ≥ catalogo → "già aggiornato".

### 4.2 Commit 5321f06 (2.5.2) — fix update-loop
- `support/updates.py`, metodo `_check_if_build_newer`: **rimosso** il ramo che ritornava `True`
  quando `first_version == second_version` su build non taggate (causava loop "update disponibile").
  Ora il confronto è solo `first_version > second_version`. Adattato dall'hotfix OCLP-CustoMac 3.0.1.
  Verificato con 5 unit test (pattern importlib + stub).
- `CHANGELOG.md`: voce "## 2.5.2".

### 4.3 NON committato — fix KDK Tahoe (2026-09-03)
- `modern_audio.py`: aggiunto metodo `requires_kernel_debug_kit() -> True`
  (Apple non fornisce più kext standalone nel sistema base da macOS 26).
  Effetto: quando Modern Audio è attivo su Tahoe, `detect.py` (riga ~540) imposta
  `KERNEL_DEBUG_KIT_REQUIRED` → il KDK viene scaricato/cachato. Senza questo, la patch
  Modern Audio su Tahoe non trova AppleHDA.kext.
- Verificato: 10/10 test funzionali + compileall OK; presente nel binario 2.5.2
  (modulo confermato nel PYZ).

### 4.4 Committato in e81278d — 2.5.3: fix + indurimento downloader turbo (2026-09-03)
- `support/network_handler.py`, classe `TurboDownloadObject` (aggiunta del fork, usata per
  InstallAssistant > 500 MB, es. 15,7 GB con 8 segmenti):
  - **Sintomo**: il download abortiva dopo tempi casuali con "Turbo download error: Download stopped"
    (log 2026-09-03: 91 s, 23 min, 89 s — tre tentativi).
  - **Cause**: (1) errore reale mascherato — un segmento fallito settava `should_stop` e il thread
    principale alzava "Download stopped" perdendo la causa; (2) nessun retry; (3) `.part` cancellati
    allo stop → resume impossibile; (4) timeout lettura 15 s troppo aggressivo; niente verifica finale.
  - **Fix**: retry per segmento (3 tentativi, `max_attempts`) con ripresa dal byte scaricato;
    `.part` conservati in caso di errore (cancellati solo su cancel utente o a merge riuscito);
    errore reale esposto (`Segment N failed after N tentativi: ...`); read timeout (10, 60);
    `Accept-Encoding: identity`; verifica dimensione mergiata vs Content-Length; reset `.part` oversize;
    contatori con lock; `mkdir` cartella padre. Verificato: 15/15 test funzionali con rete simulata
    (happy path+checksum, retry, retry esauriti, resume tra istanze, cancel) + compileall OK.
- `constants.py`: `patcher_version = "2.5.3"`; `CHANGELOG.md`: voce 2.5.3.

### 4.5 NON committato — 2.5.4: passate multiple anti-stallo (2026-09-03 notte)
- **Sintomo (da log 2.5.3, collaudo 20:00)**: `Segment 6 failed after 3 tentativi: Read timed out`
  dopo ~13 min. Pattern: TUTTI gli 8 segmenti andavano in read-timeout a ondate (~4/8/11-13 min)
  anche ai retry → stallo sistematico delle connessioni lunghe parallele (CDN/edge o router/ISP).
- **Fix in `network_handler.py` TurboDownloadObject**: (1) **passate complete del file fino a 3**
  (max_passes): passata fallita → nuova passata in resume dai .part (i segmenti completi si
  saltano); (2) un segmento che esaurisce i retry NON ferma più gli altri (finiscono la passata);
  (3) read timeout 60 → **180 s** (stalle-ma-vive non uccise); verifica: 17/17 test PASS
  (happy+checksum, drop singolo, esaurimento→completato in passata 2, fallimento permanente
  → 9 tentativi + errore reale + .part conservati, cancel) + compileall OK.
- `wx_gui/gui_macos_installer_download.py` (~riga 331): segmenti paralleli **min(4,…)** (era 8)
  per ridurre il throttling del CDN su stream Range lunghi.

### 4.6 NON committato — 2.5.5: downloader a chunk brevi (2026-09-03 notte)
- **Perche'**: misure sul campo verso swcdn.apple.com (test curl): ~350 KB/s per connessione;
  4 conn ~830 KB/s; 8 conn ~1.14 MB/s (soffitto percorso ~9 Mbps). Le connessioni lunghe
  muoiono dopo ~4-13 min (log 2.5.3/2.5.4). Verdetto: Sayyad-N/macOS-Downloader e mist-cli
  (single-stream) NON utili per la velocita'; serve parallelo a connessioni fresche.
- **Fix**: `network_handler.py` TurboDownloadObject riscritto: coda di chunk da **32 MB**,
  **8 worker**, una richiesta Range per chunk su connessione fresca (pezzo < ~4 min); chunk
  fallito ritentato 3 volte; passata fallita → nuova passata solo sui chunk mancanti (max 3
  passate); chunk completi persistiti in .partN riusati tra esecuzioni; SHA-256 streaming al
  merge + verifica dimensione + pulizia .part residui; cancel → pulizia, errore → messaggio
  reale con .part conservati. `gui_macos_installer_download.py`: 8 worker fissi (era il calcolo
  segmenti). Verificato: 19/19 test PASS + compileall OK.

- **Fix crash 2.5.6** (dopo collaudo 2.5.5): la GUI vanilla `gui_download.py` legge
  `download_obj.downloaded_file_size` per la label di avanzamento; la riscrittura a chunk
  l'aveva rimossa → AttributeError. Aggiunta **property** `downloaded_file_size` (byte su disco
  durante il download; dimensione finale dopo il merge). Regression test 4/4 PASS + compileall OK.

### 4.7 NON committato — 2.5.7: fix "installer corrotto" (race payload_path) (2026-09-04)
- **Sintomo**: dopo download riuscito (~1h50m, checksum PASS "macOS installer validated"), l'estrazione
  falliva: `installer: Error - the package path specified was invalid: .../tmpXXX/payloads/InstallAssistant.pkg`.
- **Causa radice (da fs + log)**: il pkg da 15,6 GB era finito in
  `/Applications/OpenCore-W.app/Contents/Frameworks/payloads/` (path default di payload_path nel bundle),
  mentre l'estrazione leggeva `constants.payload_path` DOPO che il mount di payloads.dmg l'aveva
  spostato su una tmp dir diversa (attach finito ~23 s dopo l'avvio download). Race + scope sul path.
- **Fix (gui_macos_installer_download.py)**: download ed estrazione usano la dir stabile
  `~/Library/Application Support/OpenCore-W/InstallAssistant.pkg`; se un installer valido per la build
  selezionata esiste gia' li', salta il download (verifica checksum locale veloce).
  Il pkg valido scaricato e' stato spostato li' (riuso, nessun re-download di 2,5 h).
- Chunk-downloader e property GUI (2.5.5/2.5.6) invariati e verificati.

### 4.9 KDK chainload nella USB con fallback locale (2026-12-01)
- `wx_gui/gui_macos_installer_flash.py`: `_kdk_chainload()` riscritta con ordine di ricerca:
  1. **`.pkg` in `/Library/Developer/KDKs`** (es. `KDK_26.7.3_25G342.pkg`) → copia diretta
  2. **DMG locale** in `~/Downloads`, `~/Desktop`, `~/Documents`, payload, `OCLP_KDK_DIR`
  3. **ricostruzione `.pkg` da KDK installato** (`pkgbuild --root ...`) — lento (~4+ min/1 GB)
  4. **download** dall'API KdkSupportPkg (comportamento precedente)
- `_chainload_metallib()` e `_kdk_chainload()` ritornano bool.
- **Verifica post-copia**: `KDK.pkg` e `MetallibSupportPkg.pkg` devono esistere in `/Library/Packages/`.
- **Avviso GUI**: se un componente manca, MessageBox warning "Offline install not complete".
- Nuovi helper: `_find_local_kdk_pkg`, `_find_local_kdk_dmg`, `_build_kdk_pkg_from_installed`,
  `_extract_kdk_dmg`, `_write_kdk_info_plist`.
- **Verificato**: `python3.11 -m py_compile` OK; import modulo OK; logica di ricerca testata sui
  KDK reali (26.7.2/25G330 → pkgbuild da installato; 26.7.3/25G342 → pkg locale;
  `OCLP_KDK_DIR=…/Installer_Tahoe_26.7.2` → DMG locale).
- Nota: `pkgbuild` su ~1 GB impiega >4 minuti — usato solo come penultimo fallback prima del download.

## 5. Confronto con OCLP-CustoMac (kgp-macPro, 2026-09-03)
- CustoMac 3.0.1: derivato di vanilla main, repo di 3 giorni, 44+9 file di delta,
  scope fail-closed (solo Modern Wireless + Modern Audio/AppleHDA), PSP custom
  `kgp-macPro/PatcherSupportPkg-laobamac` (2.0.0-tahoe-restored), FileVault-2-su-26,
  root-state machine, KDK manuale, tests/REPORTS/CI.
- **Adottato da CustoMac**: fix update-loop (§4.2) e `requires_kernel_debug_kit` (§4.3).
- **NON adottato** (decisione): PSP laobamac (binario esterno non validato), fail-closed
  registry, riorganizzazione payloads, lista modelli ridotta, root-state/lifecycle
  (gruppo B: possibile ma richiede port selettivo), KDK manuale (gruppo B),
  tests/CI CustoMac (validano i loro comportamenti).
- **Vantaggi del fork vs CustoMac**: kext CI più nuovi, ampiezza completa patchset,
  tooling update kext, allineamento Tahoe EFI/sucatalog, hardening.
- CustoMac ha ANCHE `modern_audio.py` e `cpu_missing_avx.py` (commentato) in detect.py.

## 6. Decisioni e stato operativo

- Progetto **solo locale** (2026-09-03): nessun remote, nessun push. Verificato: git init locale,
  niente FETCH_HEAD/packed-refs, `repo_link` in constants punta ancora a dortania.
- File untracked da NON committare per ora (decisione 2026-09-03, estesa): `.codewhale/`, `AGENTS.md`,
  `DEVELOPMENT_STATE.md`, `USB-OCLP-W/`, `check-3802-release.sh`,
  `ci_tooling/privileged_helper_tool/install`, `rebuild.sh`.
- `install-opencore-w.sh`: modifica preesistente di soli permessi (644→755), non toccare.
- Stile commit: messaggi in italiano, imperativo, es. "updates.py: fix same-version update loop + bump a 2.5.2".
- Identità git auto-generata: `Andre Rizzo <andrerizzo@MacBook-Pro.local>`.
- Su Tahoe il "Golden Gate" (macOS 27) NON è supportato da nessuno (né upstream né CustoMac): non implementare.
- **Aggiornamenti macOS (2026-10-30)**: per le **dot release** (es. 26.7.1 → 26.7.2 → 26.7.3) la via
  corretta è **Impostazioni di Sistema**, non la USB installer. `docs/UPDATE.md` dice esplicitamente che
  i root patch non vanno rimossi prima: vengono spazzati dall'aggiornamento e si reinstalano dopo.
  Il comando `--prepare_for_update` (LaunchDaemon `macos-update`) pulisce solo `/Library/Extensions`
  dai kext con `GPUCompanionBundles`. La USB serve per i major upgrade o le reinstallazioni pulite.
- **Diagnosi USB installer Tahoe 26.7.2 (2026-10-30)**: la chiavetta era **corretta**. Verificato: volume
  blessed con `boot.efi`, `BaseSystem.dmg` 1.464.332.299 byte + chunklist, `SharedSupport.dmg` 18,4 GB,
  `Library/Packages` con `AutoPkg-Assets.pkg` e `KDK.pkg`, ESP con `EFI/OC` (w5, OC 1.0.7, 25 kext) +
  `System/Library/CoreServices/boot.efi` (layout bootstrap, **non** `EFI/BOOT`: non è un difetto).
  Il fallimento era `OSISClient: Authorization failed: -60006` = `errAuthorizationCanceled`, cioè la
  finestra di autorizzazione annullata dopo 10 s. Nessun problema di file, EFI o seal.
- **MetallibSupportPkg (2026-11-05)**: il manifest non contiene **nessuna** build Tahoe (`25G*`); solo
  `24G*`/`24H*` (Sequoia). Quindi `No metallibs found for <build> (26.x)` è il comportamento normale su
  Tahoe e non un difetto — non va inseguito come bug.
- **Comportamento KDK (2026-11-30)**: OCLP **controlla già prima il locale** (`/Library/Developer/KDKs`:
  cartella `.kdk` valida, poi backup `.pkg` con ripristino automatico). I difetti reali erano di UI
  (annunciava "Downloading…" anche senza download) e di robustezza (crash del frame durante il
  ripristino); entrambi corretti in w6.
- **Kernel collection (2026-12-01)**: per validare una patch kernel byte-precise va usata la collection del
  **sistema installato** (`/System/Library/KernelCollections/BootKernelExtensions.kc`), **non** quella
  della BaseSystem dell'installer: contengono un `IOHIDFamily` diverso e portano a falsi negativi.
  Strumento dedicato: `ci_tooling/check_kernel_patches.py` (step 0c di `rebuild.sh`).
- **Installazione pulita da USB su Tahoe: non percorribile** (2026-12-01). La BaseSystem 26.7.3 non
  contiene alcun driver Intel HD4000 (né su disco né nelle kernel collection), quindi l'installer non
  riesce a inizializzare la grafica: barra a metà, puntatore, riavvio del boot. Non è un difetto della
  chiavetta: OCLP può installare i kext GPU solo **dopo** l'installazione (root patch). Il chainload
  metallib non aiuta: su Tahoe il manifest non ha build `25G*`.
  Percorsi che funzionano: aggiornamento in place da Impostazioni di Sistema, oppure installazione su un
  **secondo volume APFS** lanciata dal sistema in esecuzione (dove la grafica funziona).
  Avviare `Install macOS Tahoe.app` dal Finder mentre si è in macOS funziona; avviare la chiavetta no.

## 7. Prossimi passi possibili (non decisi)

**Pendenti per l'utente (w7):**
1. Rieseguire `USB-OCLP-W/2-Installa-Automazioni.command` (richiede `sudo`) per portare la **copia
   canonica** (oggi **w6**) alla w7: è quella che le automazioni eseguono in background.
2. Con l'app w7: **rigenerare e reinstallare la EFI** sul disco interno, poi **rifare il root patching**.
3. Verificare che `rebuild.sh` mostri lo step 0c con la variante scelta prima della build.
4. **Installazione pulita di Tahoe**: non perseguirla dalla USB (vedi §6); se serve, usare il secondo
   volume APFS dal sistema in esecuzione.

**Da monitorare:**
- Upstream: nessuna 3.0.0 finale ancora; ultima release `3.0.0-rc.5`. Continuare con `git fetch` +
  merge quando arrivano commit funzionali (adottare i fix, evitare i downgrade di kext/OpenCore).
- Collaudo completo riuscito (download/skip → estrazione → flash USB, linea 2.5.8).
- Eventuali nuovi lavori (es. Gruppo B da CustoMac: root-state machine) solo su richiesta con piano
  file-per-file. Riparare `.build_venv` 3.14 oppure continuare con python3.11.
