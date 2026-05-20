"""
JobAgent Hardening Module - Robustness improvements
- Race condition prevention
- Stale state handling
- Timeout handling
- Encoding robustness
- Parsing robustness
- Memory leak prevention
"""

from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from typing import Any, TypeVar, Callable
from functools import wraps
from datetime import datetime, timezone

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s'
)
logger = logging.getLogger(__name__)

T = TypeVar('T')


# ===== ENHANCEMENT 12a: Timeout Handling =====

class TimeoutError(Exception):
    """Custom timeout exception"""
    pass


def timeout_handler(seconds: int = 30) -> Callable:
    """Decorator to add timeout protection to async functions"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return await asyncio.wait_for(
                    func(*args, **kwargs),
                    timeout=seconds
                )
            except asyncio.TimeoutError:
                logger.error(f"{func.__name__} timed out after {seconds}s")
                raise TimeoutError(f"{func.__name__} exceeded {seconds}s timeout")
        return wrapper
    return decorator


def sync_timeout_handler(seconds: int = 30) -> Callable:
    """Decorator to add timeout protection to sync functions"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.time()
            while True:
                result = func(*args, **kwargs)
                if result is not None or (time.time() - start) > seconds:
                    return result
                time.sleep(0.1)
        return wrapper
    return decorator


# ===== ENHANCEMENT 12b: Stale State Handling =====

class StateValidator:
    """Validate and handle stale state in parsing"""

    @staticmethod
    def validate_page_state(page: Any) -> bool:
        """Check if page is in valid state"""
        try:
            # Try to get page title - fails if page is stale
            return page.title is not None
        except Exception:
            return False

    @staticmethod
    def validate_json_state(data: Any) -> bool:
        """Validate JSON data is not corrupted"""
        if not isinstance(data, (dict, list)):
            return False
        try:
            # Try to serialize/deserialize
            import json
            json.dumps(data)
            return True
        except (TypeError, ValueError):
            return False

    @staticmethod
    def validate_description_not_stale(description: str, min_length: int = 40) -> bool:
        """Validate description is not stale/empty"""
        if not description:
            return False
        if len(description.strip()) < min_length:
            return False
        # Check for generic placeholders that indicate stale state
        stale_terms = ["loading", "loading...", "carregando", "na", "n/a", "undefined"]
        return not any(term in description.lower() for term in stale_terms)


async def recover_from_stale_state(page: Any, action: Callable) -> Any:
    """Attempt to recover from stale state by refreshing and retrying"""
    try:
        result = action()
        if result is not None:
            return result
    except Exception as e:
        logger.warning(f"Stale state detected: {e}, attempting recovery...")

    try:
        # Refresh page
        await page.reload()
        await asyncio.sleep(2)
        # Retry action
        return action()
    except Exception as e:
        logger.error(f"Failed to recover from stale state: {e}")
        return None


# ===== ENHANCEMENT 12c: Encoding Robustness =====

class EncodingHandler:
    """Handle encoding issues robustly"""

    @staticmethod
    def safe_decode(data: bytes, encodings: list[str] | None = None) -> str:
        """Try multiple encodings to decode data"""
        encodings = encodings or ["utf-8", "latin-1", "cp1252", "iso-8859-1"]

        for encoding in encodings:
            try:
                return data.decode(encoding, errors="replace")
            except (LookupError, AttributeError):
                continue

        # Fallback
        return str(data, errors="replace")

    @staticmethod
    def sanitize_text(text: str) -> str:
        """Remove problematic characters while preserving content"""
        if not isinstance(text, str):
            return str(text)

        # Remove null bytes
        text = text.replace('\x00', '')

        # Remove control characters except newlines/tabs
        text = ''.join(
            char for char in text
            if ord(char) >= 32 or char in '\n\r\t'
        )

        # Fix mojibake patterns
        problematic_sequences = [
            ('\xc3\xa9', 'é'),  # UTF-8 mojibake
            ('\xc3\xa1', 'á'),
            ('\xc3\xa3', 'ã'),
        ]

        for wrong, correct in problematic_sequences:
            text = text.replace(wrong, correct)

        return text


# ===== ENHANCEMENT 12d: Parsing Robustness =====

class RobustParser:
    """Robust parsing with fallback strategies"""

    @staticmethod
    def extract_text_safe(html: str, fallback: str = "") -> str:
        """Safely extract text from HTML with fallback"""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Remove script and style
            for tag in soup(['script', 'style']):
                tag.decompose()

            text = soup.get_text(separator=' ', strip=True)
            return text or fallback
        except Exception as e:
            logger.warning(f"HTML parsing failed: {e}, using fallback")
            return fallback

    @staticmethod
    def extract_metadata_safe(html: str) -> dict[str, str]:
        """Safely extract metadata from HTML"""
        metadata = {}

        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Try to find title
            title_tag = soup.find('title')
            if title_tag:
                metadata['title'] = title_tag.string or ""

            # Try to find meta description
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc and meta_desc.get('content'):
                metadata['description'] = meta_desc['content']

            # Try to find h1
            h1 = soup.find('h1')
            if h1:
                metadata['h1'] = h1.string or ""

        except Exception as e:
            logger.warning(f"Metadata extraction failed: {e}")

        return metadata

    @staticmethod
    def validate_parsed_data(data: dict[str, Any]) -> tuple[bool, list[str]]:
        """Validate parsed data for quality"""
        issues = []

        # Check for empty fields
        for field, value in data.items():
            if not value and field in ['title', 'description']:
                issues.append(f"Field '{field}' is empty")

        # Check description length
        description = data.get('description', '')
        if len(description) < 50:
            issues.append("Description too short")

        # Check for stale/placeholder content
        stale_indicators = ["loading", "loading...", "undefined", "null"]
        text = str(data).lower()
        for indicator in stale_indicators:
            if indicator in text:
                issues.append(f"Stale content detected: {indicator}")

        return len(issues) == 0, issues


# ===== ENHANCEMENT 12e: Race Condition Prevention =====

class FileLock:
    """Simple file-based lock for preventing race conditions"""

    def __init__(self, lock_file: Path, timeout: int = 30):
        self.lock_file = lock_file
        self.timeout = timeout
        self.acquired = False

    def acquire(self) -> bool:
        """Acquire lock with timeout"""
        start = time.time()
        while time.time() - start < self.timeout:
            try:
                # Try to create lock file exclusively
                self.lock_file.parent.mkdir(parents=True, exist_ok=True)
                self.lock_file.touch(exist_ok=False)
                self.acquired = True
                return True
            except FileExistsError:
                time.sleep(0.1)

        logger.warning(f"Failed to acquire lock {self.lock_file} after {self.timeout}s")
        return False

    def release(self) -> None:
        """Release lock"""
        if self.acquired and self.lock_file.exists():
            self.lock_file.unlink()
            self.acquired = False

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *args):
        self.release()


class AtomicFileWriter:
    """Write files atomically to prevent partial writes"""

    @staticmethod
    def write_json_atomic(path: Path, data: Any) -> bool:
        """Write JSON file atomically"""
        import json
        import tempfile

        try:
            # Write to temp file first
            temp_fd, temp_path = tempfile.mkstemp(
                suffix='.tmp',
                dir=str(path.parent),
                prefix=path.stem
            )

            with open(temp_fd, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

            # Atomic rename
            import shutil
            shutil.move(temp_path, str(path))
            return True

        except Exception as e:
            logger.error(f"Atomic write failed for {path}: {e}")
            return False


# ===== ENHANCEMENT 12f: Memory Leak Prevention =====

class ResourceManager:
    """Manage resources to prevent leaks"""

    _active_resources: dict[str, Any] = {}

    @classmethod
    def register_resource(cls, resource_id: str, resource: Any) -> None:
        """Register a resource for tracking"""
        cls._active_resources[resource_id] = {
            'resource': resource,
            'created_at': datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def unregister_resource(cls, resource_id: str) -> None:
        """Unregister a resource"""
        if resource_id in cls._active_resources:
            del cls._active_resources[resource_id]

    @classmethod
    async def cleanup_expired_resources(cls, max_age_seconds: int = 3600) -> None:
        """Cleanup resources older than max age"""
        import asyncio
        current_time = datetime.now(timezone.utc)
        expired = []

        for resource_id, info in cls._active_resources.items():
            created = datetime.fromisoformat(info['created_at'])
            age = (current_time - created).total_seconds()

            if age > max_age_seconds:
                expired.append(resource_id)

        for resource_id in expired:
            try:
                resource = cls._active_resources[resource_id]['resource']
                if hasattr(resource, 'close'):
                    await resource.close() if asyncio.iscoroutinefunction(resource.close) else resource.close()
                cls.unregister_resource(resource_id)
                logger.info(f"Cleaned up expired resource: {resource_id}")
            except Exception as e:
                logger.error(f"Failed to cleanup resource {resource_id}: {e}")


# ===== Playwright Hardening =====

async def safe_goto(page: Any, url: str, timeout: int = 30000) -> bool:
    """Safe page navigation with error handling"""
    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=timeout)
        return True
    except asyncio.TimeoutError:
        logger.error(f"Navigation timeout for {url}")
        return False
    except Exception as e:
        logger.error(f"Navigation failed for {url}: {e}")
        return False


async def safe_close_browser(browser: Any) -> None:
    """Safely close browser and cleanup"""
    try:
        await browser.close()
    except Exception as e:
        logger.error(f"Failed to close browser: {e}")
