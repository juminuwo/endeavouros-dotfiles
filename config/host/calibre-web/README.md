# Calibre-Web

Native Calibre owns the managed library under `/mnt/Main/ebooks/calibre-library`. Import books there through Calibre. Keep source files in `/mnt/Main/ebooks/archive`.

## First run

Create the library in native Calibre before starting the web service. Once its `metadata.db` exists, link the tracked Compose file and start the stack:

```sh
mkdir -p ~/services/calibre-web/config
cd ~/services/calibre-web
ln -s ~/git/endeavouros-dotfiles/config/host/calibre-web/compose.yaml .
docker compose up -d
```

Visit `http://localhost:8083`. Set **Location of Calibre database** to `/books`. Sign in with the initial `admin` / `admin123` credentials and change the password. For OPDS clients, use port 8083 and the path `/opds` on the LAN host.

## Japanese EPUBs

After an import, run `repair-japanese-epubs` to audit writing mode. If the report identifies a repairable book, close native Calibre and stop Calibre-Web before applying the fix. From the Compose directory run:

```sh
docker compose stop
repair-japanese-epubs --book-id ID --fix
docker compose start
```

Replace `ID` with the book's numeric Calibre ID. The tool stages and validates the repair with EPUBCheck and saves the original and a manifest under `/mnt/Main/ebooks/archive/backups/japanese-epubs/`. Calibre can later change the EPUB by recording reading position. Re-run the audit to check writing mode.

If EPUBCheck rejects EPUB 3 features in an EPUB 2 package, stage a separate upgrade with `ebook-polish --upgrade-book input.epub upgraded.epub`. Validate with `epubcheck`, audit writing mode, and compare spine order, normalized text and image hashes with the original before replacing the format through `calibredb add_format`. Keep a backup of the original. A general ebook conversion can rewrite content and layout.
