"""
network_handler.py: Library dedicated to Network Handling tasks including downloading files

Primarily based around the DownloadObject class, which provides a simple
object for libraries to query download progress and status
"""

import time
import requests
import threading
import logging
import enum
import hashlib
import atexit

from typing import Optional, Union
from pathlib import Path

from . import utilities

SESSION = requests.Session()


class DownloadStatus(enum.Enum):
    """
    Enum for download status
    """

    INACTIVE:    str = "Inactive"
    DOWNLOADING: str = "Downloading"
    ERROR:       str = "Error"
    COMPLETE:    str = "Complete"


class NetworkUtilities:
    """
    Utilities for network related tasks, primarily used for downloading files
    """

    def __init__(self, url: str = None) -> None:
        self.url: str = url

        if self.url is None:
            self.url = "https://github.com"


    def verify_network_connection(self) -> bool:
        """
        Verifies that the network is available

        Returns:
            bool: True if network is available, False otherwise
        """

        try:
            requests.head(self.url, timeout=5, allow_redirects=True)
            return True
        except (
            requests.exceptions.Timeout,
            requests.exceptions.TooManyRedirects,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError
        ):
            return False

    def validate_link(self) -> bool:
        """
        Check for error

        Returns:
            bool: True if link is valid, False otherwise
        """
        try:
            response = SESSION.head(self.url, timeout=5, allow_redirects=True)
            response.raise_for_status()
            return True
        except (
            requests.exceptions.Timeout,
            requests.exceptions.TooManyRedirects,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError
        ):
            return False


    def get(self, url: str, **kwargs) -> requests.Response:
        """
        Wrapper for requests's get method
        Implement additional error handling

        Parameters:
            url (str): URL to get
            **kwargs: Additional parameters for requests.get

        Returns:
            requests.Response: Response object from requests.get
        """

        result: requests.Response = None

        try:
            result = SESSION.get(url, **kwargs)
        except (
            requests.exceptions.Timeout,
            requests.exceptions.TooManyRedirects,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError
        ) as error:
            logging.warning(f"Error calling requests.get: {error}")
            # Return empty response object
            return requests.Response()

        return result

    def post(self, url: str, **kwargs) -> requests.Response:
        """
        Wrapper for requests's post method
        Implement additional error handling

        Parameters:
            url (str): URL to post
            **kwargs: Additional parameters for requests.post

        Returns:
            requests.Response: Response object from requests.post
        """

        result: requests.Response = None

        try:
            result = SESSION.post(url, **kwargs)
        except (
            requests.exceptions.Timeout,
            requests.exceptions.TooManyRedirects,
            requests.exceptions.ConnectionError,
            requests.exceptions.HTTPError
        ) as error:
            logging.warning(f"Error calling requests.post: {error}")
            # Return empty response object
            return requests.Response()

        return result


class DownloadObject:
    """
    Object for downloading files from the network

    Usage:
        >>> download_object = DownloadObject(url, path)
        >>> download_object.download(display_progress=True)

        >>> if download_object.is_active():
        >>>     print(download_object.get_percent())

        >>> if not download_object.download_complete:
        >>>     print("Download failed")

        >>> print("Download complete"")

    """

    def __init__(self, url: str, path: str, checksum_algo: Optional["hashlib._Hash"] = None) -> None:
        self.url:       str = url
        self.status:    str = DownloadStatus.INACTIVE
        self.error_msg: str = ""
        self.filename:  str = self._get_filename()

        self.filepath:  Path = Path(path)

        self.total_file_size:      float = 0.0
        self.downloaded_file_size: float = 0.0
        self.start_time:           float = time.time()

        self.error:             bool = False
        self.should_stop:       bool = False
        self.download_complete: bool = False
        self.has_network:       bool = NetworkUtilities(self.url).verify_network_connection()

        self.active_thread: threading.Thread = None

        self.checksum = None
        self._checksum_storage: Optional[hashlib._Hash] = checksum_algo

        if self.has_network:
            self._populate_file_size()


    def __del__(self) -> None:
        self.stop()


    def download(self, display_progress: bool = False, spawn_thread: bool = True) -> None:
        """
        Download the file

        Spawns a thread to download the file, so that the main thread can continue
        Note sleep is disabled while the download is active

        Parameters:
            display_progress (bool): Display progress in console
            spawn_thread (bool): Spawn a thread to download the file, otherwise download in the current thread
            verify_checksum (Optional[hashlib._Hash]): Checksum algorithm to use for verifying the download, optional

        """
        self.status = DownloadStatus.DOWNLOADING
        logging.info(f"Starting download: {self.filename}")
        if spawn_thread:
            if self.active_thread:
                logging.error("Download already in progress")
                return
            self.active_thread = threading.Thread(target=self._download, args=(display_progress,))
            self.active_thread.start()
            return

        self._download(display_progress)


    def download_simple(self, verify_checksum: bool = False) -> Union[str, bool]:
        """
        Alternative to download(), mimics  utilities.py's old download_file() function

        Parameters:
            verify_checksum (bool): Return checksum of downloaded file if True

        Returns:
            If verify_checksum is True, returns the checksum of the downloaded file
            Otherwise, returns True if download was successful, False otherwise
        """

        if verify_checksum:
            self._checksum_storage = hashlib.sha256()

        self.download(spawn_thread=False)

        if not self.download_complete:
            return False

        return self._checksum_storage.hexdigest() if self._checksum_storage else True


    def _get_filename(self) -> str:
        """
        Get the filename from the URL

        Returns:
            str: Filename
        """

        return Path(self.url).name


    def _populate_file_size(self) -> None:
        """
        Get the file size of the file to be downloaded

        If unable to get file size, set to zero
        """

        try:
            result = SESSION.head(self.url, allow_redirects=True, timeout=5)
            if 'Content-Length' in result.headers:
                self.total_file_size = float(result.headers['Content-Length'])
            else:
                raise Exception("Content-Length missing from headers")
        except Exception as e:
            logging.error(f"Error determining file size {self.url}: {str(e)}")
            logging.error("Assuming file size is 0")
            self.total_file_size = 0.0


    def _update_checksum(self, chunk: bytes) -> None:
        """
        Update checksum with new chunk

        Parameters:
            chunk (bytes): Chunk to update checksum with
        """
        if self._checksum_storage:
            self._checksum_storage.update(chunk)


    def _prepare_working_directory(self, path: Path) -> bool:
        """
        Validates working enviroment, including free space and removing existing files

        Parameters:
            path (str): Path to the file

        Returns:
            bool: True if successful, False if not
        """

        try:
            if Path(path).exists():
                logging.info(f"Deleting existing file: {path}")
                Path(path).unlink()
                return True

            if not Path(path).parent.exists():
                logging.info(f"Creating directory: {Path(path).parent}")
                Path(path).parent.mkdir(parents=True, exist_ok=True)

            available_space = utilities.get_free_space(Path(path).parent)
            if self.total_file_size > available_space:
                msg = f"Not enough free space to download {self.filename}, need {utilities.human_fmt(self.total_file_size)}, have {utilities.human_fmt(available_space)}"
                logging.error(msg)
                raise Exception(msg)

        except Exception as e:
            self.error = True
            self.error_msg = str(e)
            self.status = DownloadStatus.ERROR
            logging.error(f"Error preparing working directory {path}: {self.error_msg}")
            return False

        logging.info(f"- Directory ready: {path}")
        return True


    def _download(self, display_progress: bool = False) -> None:
        """
        Download the file

        Libraries should invoke download() instead of this method

        Parameters:
            display_progress (bool): Display progress in console
        """

        utilities.disable_sleep_while_running()

        try:
            if not self.has_network:
                raise Exception("No network connection")

            if self._prepare_working_directory(self.filepath) is False:
                raise Exception(self.error_msg)

            response = NetworkUtilities().get(self.url, stream=True, timeout=10)

            atexit.register(self.stop)
            with open(self.filepath, 'wb') as file:
                for i, chunk in enumerate(response.iter_content(1024 * 1024 * 4)):
                    if self.should_stop:
                        raise Exception("Download stopped")
                    if chunk:
                        file.write(chunk)
                        self.downloaded_file_size += len(chunk)
                        if self._checksum_storage:
                            self._update_checksum(chunk)
                        if display_progress and i % 100:
                            if self.total_file_size == 0.0:
                                print(f"Downloaded {utilities.human_fmt(self.downloaded_file_size)} of {self.filename}")
                            else:
                                print(f"Downloaded {self.get_percent():.2f}% of {self.filename} ({utilities.human_fmt(self.get_speed())}/s) ({self.get_time_remaining():.2f} seconds remaining)")

                if self.total_file_size > 0 and self.downloaded_file_size < self.total_file_size:
                    raise Exception(f"Download troncato: scaricati {utilities.human_fmt(self.downloaded_file_size)}, attesi {utilities.human_fmt(self.total_file_size)}")

                self.download_complete = True
                self.status = DownloadStatus.COMPLETE
                logging.info(f"Download complete: {self.filename}")
                logging.info("Stats:")
                logging.info(f"- Downloaded size: {utilities.human_fmt(self.downloaded_file_size)}")
                logging.info(f"- Time elapsed: {(time.time() - self.start_time):.2f} seconds")
                logging.info(f"- Speed: {utilities.human_fmt(self.downloaded_file_size / (time.time() - self.start_time))}/s")
                logging.info(f"- Location: {self.filepath}")
                if self._checksum_storage:
                    self.checksum = self._checksum_storage.hexdigest()
                    logging.info(f"Checksum: {self.checksum}")
        except Exception as e:
            self.error = True
            self.error_msg = str(e)
            self.status = DownloadStatus.ERROR
            logging.error(f"Error downloading {self.url}: {self.error_msg}")

        utilities.enable_sleep_after_running()


    def get_percent(self) -> float:
        """
        Query the download percent

        Returns:
            float: The download percent, or -1 if unknown
        """

        if self.total_file_size == 0.0:
            return -1
        return self.downloaded_file_size / self.total_file_size * 100


    def get_speed(self) -> float:
        """
        Query the download speed

        Returns:
            float: The download speed in bytes per second
        """

        return self.downloaded_file_size / (time.time() - self.start_time)


    def get_time_remaining(self) -> float:
        """
        Query the time remaining for the download

        Returns:
            float: The time remaining in seconds, or -1 if unknown
        """

        if self.total_file_size == 0.0:
            return -1
        speed = self.get_speed()
        if speed <= 0:
            return -1
        return (self.total_file_size - self.downloaded_file_size) / speed


    def get_file_size(self) -> float:
        """
        Query the file size of the file to be downloaded

        Returns:
            float: The file size in bytes, or 0.0 if unknown
        """

        return self.total_file_size


    def is_active(self) -> bool:
        """
        Query if the download is active

        Returns:
            boolean: True if active, False if completed, failed, stopped, or inactive
        """

        if self.status == DownloadStatus.DOWNLOADING:
            return True
        return False


    def stop(self) -> None:
        """
        Stop the download

        If the download is active, this function will hold the thread until stopped
        """

        self.should_stop = True
        if self.active_thread:
            while self.active_thread.is_alive():
                time.sleep(1)


class TurboDownloadObject:
    """
    Downloader parallelo a chunk brevi con connessione fresca per pezzo.

    Motivazione (misure sul campo verso swcdn.apple.com): le connessioni lunghe
    muoiono dopo alcuni minuti e la velocita' per-connessione e' limitata
    (~350 KB/s); il throughput aggregato sale con piu' connessioni (~830 KB/s a 4,
    ~1.1 MB/s a 8). Lavorando a chunk di ~32 MB ogni pezzo si completa prima della
    morte tipica della connessione; i pezzi falliti vengono ritentati (max_attempts)
    e, se la passata non si completa, una nuova passata riprende solo i chunk
    mancanti (max_passes). I chunk scaricati restano su disco (.partN) e vengono
    riutilizzati tra esecuzioni (resume).
    """

    CHUNK_SIZE: int = 32 * 1024 * 1024  # 32 MB per pezzo (connessione < ~4 min a ~145 KB/s)

    def __init__(self, url: str, path: str, checksum_algo=None, segments: int = 8) -> None:
        self.url:       str = url
        self.filepath:  Path = Path(path)
        self.filename:  str = self.filepath.name
        self.workers:   int = max(1, min(8, segments or 8))
        self.chunk_size: int = self.CHUNK_SIZE

        self.total_file_size:      float = 0.0
        self.start_time:           float = time.time()

        self.error:             bool = False
        self.error_msg:         str = ""
        self.should_stop:       bool = False
        self.download_complete: bool = False
        self.checksum = None
        self._checksum_storage = checksum_algo
        self.status: str = DownloadStatus.INACTIVE

        self.max_attempts: int = 3  # tentativi per chunk
        self.max_passes: int = 3    # passate complete del file
        self._lock: threading.Lock = threading.Lock()
        self.active_thread: threading.Thread = None
        self._chunk_spans: list = []

        self.has_network: bool = NetworkUtilities(self.url).verify_network_connection()
        if self.has_network:
            self._populate_file_size()

    def _populate_file_size(self) -> None:
        try:
            result = SESSION.head(self.url, allow_redirects=True, timeout=10)
            if "Content-Length" not in result.headers:
                raise Exception("Content-Length missing from headers")
            self.total_file_size = float(result.headers["Content-Length"])
            accept_ranges = result.headers.get("Accept-Ranges", "").lower()
            if accept_ranges != "bytes":
                logging.info("Server senza supporto Range: download a chunk disattivato (worker singolo)")
                self.workers = 1
                self.chunk_size = int(self.total_file_size)
        except Exception as e:
            logging.error(f"Error determining file size: {e}")
            self.total_file_size = 0.0

    # ---- API pubbliche (usate dalla GUI) ----

    def download(self, display_progress: bool = False, spawn_thread: bool = True) -> None:
        self.status = DownloadStatus.DOWNLOADING
        logging.info(f"Starting turbo download ({self.workers} worker, chunk {self.chunk_size // (1024*1024)} MB): {self.filename}")
        if spawn_thread:
            if self.active_thread and self.active_thread.is_alive():
                return
            self.active_thread = threading.Thread(target=self._download, args=(display_progress,))
            self.active_thread.start()
            return
        self._download(display_progress)

    def is_active(self) -> bool:
        return self.status == DownloadStatus.DOWNLOADING

    def get_file_size(self) -> float:
        return self.total_file_size

    @property
    def downloaded_file_size(self) -> float:
        """
        Byte attualmente su disco (chunk completi + chunk parziale).
        Dopo il merge restituisce la dimensione del file finale.
        Mantiene l'API compatibile con la GUI (DownloadFrame di gui_download.py).
        """
        if self.download_complete:
            try:
                return float(self.filepath.stat().st_size)
            except OSError:
                return 0.0
        return self._downloaded_bytes_on_disk()

    def get_percent(self) -> float:
        if self.total_file_size <= 0:
            return -1
        done = self._downloaded_bytes_on_disk()
        return done / self.total_file_size * 100

    def get_speed(self) -> float:
        elapsed = time.time() - self.start_time
        if elapsed <= 0 or self.total_file_size <= 0:
            return 0
        return self._downloaded_bytes_on_disk() / elapsed

    def get_time_remaining(self) -> float:
        speed = self.get_speed()
        if speed <= 0:
            return -1
        return (self.total_file_size - self._downloaded_bytes_on_disk()) / speed

    def stop(self) -> None:
        self.should_stop = True
        if self.active_thread:
            while self.active_thread.is_alive():
                time.sleep(0.2)

    # ---- interni ----

    def _chunk_path(self, idx: int) -> Path:
        return Path(str(self.filepath) + f".part{idx}")

    def _build_chunk_spans(self) -> list:
        total = int(self.total_file_size)
        spans = []
        start = 0
        while start < total:
            end = min(start + self.chunk_size - 1, total - 1)
            spans.append((start, end))
            start = end + 1
        return spans

    def _downloaded_bytes_on_disk(self) -> float:
        done = 0.0
        for start, end in self._chunk_spans:
            p = self._chunk_path(start // self.chunk_size) if self.chunk_size else None
            try:
                if p and p.exists():
                    done += min(p.stat().st_size, end - start + 1)
            except OSError:
                pass
        return done

    def _download(self, display_progress: bool = False) -> None:
        utilities.disable_sleep_while_running()
        try:
            if self.total_file_size <= 0:
                raise Exception("No file size determined")
            self.filepath.parent.mkdir(parents=True, exist_ok=True)
            self._chunk_spans = self._build_chunk_spans()

            for _pass in range(1, self.max_passes + 1):
                if self.should_stop:
                    raise Exception("Download stopped")
                self.error = False
                self.error_msg = ""
                failed = self._run_pass()
                if self.should_stop:
                    raise Exception("Download stopped")
                if failed:
                    if _pass < self.max_passes:
                        logging.warning(f"Turbo download: passata {_pass}/{self.max_passes} fallita su {len(failed)} chunk — nuova passata (resume)")
                        continue
                    raise Exception(self.error_msg or f"Chunk falliti dopo {self.max_passes} passate: {len(failed)}")

            # cancellazione esplicita richiesta SOLO dall'utente: qui non puo' accadere
            self._merge()
            merged_size = self.filepath.stat().st_size
            if merged_size != int(self.total_file_size):
                raise Exception(f"Download troncato: mergiato {merged_size}, attesi {int(self.total_file_size)}")

            self.download_complete = True
            self.status = DownloadStatus.COMPLETE
            logging.info(f"Turbo download complete: {self.filename}")
            if self._checksum_storage:
                self.checksum = self._checksum_storage.hexdigest()
        except Exception as e:
            self.error = True
            self.error_msg = str(e)
            self.status = DownloadStatus.ERROR
            logging.error(f"Turbo download error: {e}")
        utilities.enable_sleep_after_running()

    def _run_pass(self) -> list:
        """Una passata: ogni worker prende il prossimo chunk non completo. Ritorna gli indici falliti."""
        n = len(self._chunk_spans)
        next_idx = [0]
        failed = []

        def worker() -> None:
            while True:
                if self.should_stop:
                    return
                with self._lock:
                    idx = next_idx[0]
                    if idx >= n:
                        return
                    next_idx[0] = idx + 1
                ok = self._try_chunk(idx)
                if not ok and not self.should_stop:
                    with self._lock:
                        failed.append(idx)

        threads = [threading.Thread(target=worker, daemon=True) for _ in range(self.workers)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        return failed

    def _try_chunk(self, idx: int) -> bool:
        start, end = self._chunk_spans[idx]
        span = end - start + 1
        dest = self._chunk_path(idx)
        for attempt in range(1, self.max_attempts + 1):
            if self.should_stop:
                return False
            try:
                if dest.exists() and dest.stat().st_size >= span:
                    return True  # chunk gia' completo (resume tra esecuzioni)
                headers = {"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity"}
                resp = SESSION.get(self.url, headers=headers, stream=True, timeout=(10, 180))
                written = 0
                with open(dest, "wb") as f:
                    for chunk in resp.iter_content(1024 * 1024 * 2):
                        if self.should_stop:
                            return False
                        if chunk:
                            f.write(chunk)
                            written += len(chunk)
                if written < span:
                    raise Exception(f"risposta corta chunk {idx}: {written} di {span} bytes")
                return True
            except Exception as e:
                if self.should_stop:
                    return False
                if attempt >= self.max_attempts:
                    with self._lock:
                        self.error = True
                        self.error_msg = f"Chunk {idx} failed after {attempt} tentativi: {e}"
                    logging.error(self.error_msg)
                    return False
                logging.warning(f"  Chunk {idx}: errore (tentativo {attempt}/{self.max_attempts}): {e}")
                time.sleep(min(1.5 * attempt, 10))
        return False

    def _merge(self) -> None:
        logging.info("Merging chunks...")
        with open(self.filepath, "wb") as out:
            for idx in range(len(self._chunk_spans)):
                seg_path = self._chunk_path(idx)
                with open(seg_path, "rb") as f:
                    while True:
                        chunk = f.read(1024 * 1024 * 8)
                        if not chunk:
                            break
                        out.write(chunk)
                        if self._checksum_storage:
                            self._checksum_storage.update(chunk)
                seg_path.unlink()
        # pulizia di eventuali .part residui (es. run precedenti con dimensioni diverse)
        for stale in self.filepath.parent.glob(self.filepath.name + ".part*"):
            stale.unlink()
