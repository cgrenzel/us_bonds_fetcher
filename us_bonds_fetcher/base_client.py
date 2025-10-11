"""
Base API client with retry logic, rate limiting, and error handling.
"""

import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Callable
from datetime import datetime, timedelta

import requests
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from ratelimit import limits, sleep_and_retry


logger = logging.getLogger(__name__)


class APIError(Exception):
    """Base exception for API errors."""
    
    pass


class RateLimitError(APIError):
    """Raised when rate limit is exceeded."""
    
    pass


class AuthenticationError(APIError):
    """Raised when authentication fails."""
    
    pass


class DataValidationError(APIError):
    """Raised when data validation fails."""
    
    pass


class BaseAPIClient(ABC):
    """Base class for all API clients with common functionality."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
        rate_limit_calls: int = 60,
        rate_limit_period: int = 60,
    ) -> None:
        """
        Initialize base API client.
        
        Args:
            api_key: Optional API key for authentication
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            rate_limit_calls: Maximum calls per period
            rate_limit_period: Rate limit period in seconds
        """
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        self.rate_limit_calls = rate_limit_calls
        self.rate_limit_period = rate_limit_period
        
        self.session = requests.Session()
        self.session.headers.update(self._get_default_headers())
        
        # Statistics tracking
        self._stats = {
            "total_requests": 0,
            "successful_requests": 0,
            "failed_requests": 0,
            "last_request_time": None,
        }
    
    @abstractmethod
    def _get_base_url(self) -> str:
        """Get base URL for the API."""
        pass
    
    def _get_default_headers(self) -> Dict[str, str]:
        """Get default headers for requests."""
        return {
            "User-Agent": "us-bonds-fetcher/0.1.0",
            "Accept": "application/json",
        }
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.exceptions.Timeout, requests.exceptions.ConnectionError)),
    )
    def _make_request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> requests.Response:
        """
        Make HTTP request with retry logic.
        
        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint
            params: Query parameters
            data: Request body data
            headers: Additional headers
            
        Returns:
            Response object
            
        Raises:
            APIError: On API errors
            RateLimitError: On rate limit exceeded
            AuthenticationError: On authentication failure
        """
        url = f"{self._get_base_url()}/{endpoint.lstrip('/')}"
        
        request_headers = self.session.headers.copy()
        if headers:
            request_headers.update(headers)
        
        self._stats["total_requests"] += 1
        self._stats["last_request_time"] = datetime.now()
        
        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=data,
                headers=request_headers,
                timeout=self.timeout,
            )
            
            # Check for rate limiting
            if response.status_code == 429:
                self._stats["failed_requests"] += 1
                raise RateLimitError(f"Rate limit exceeded for {url}")
            
            # Check for authentication errors
            if response.status_code == 401:
                self._stats["failed_requests"] += 1
                raise AuthenticationError(f"Authentication failed for {url}")
            
            # Raise for other HTTP errors
            response.raise_for_status()
            
            self._stats["successful_requests"] += 1
            logger.debug(f"Successful request to {url}")
            
            return response
            
        except requests.exceptions.Timeout as e:
            self._stats["failed_requests"] += 1
            logger.error(f"Request timeout for {url}: {e}")
            raise
        except requests.exceptions.RequestException as e:
            self._stats["failed_requests"] += 1
            logger.error(f"Request failed for {url}: {e}")
            raise APIError(f"API request failed: {e}") from e
    
    def _get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> requests.Response:
        """Make GET request."""
        return self._make_request("GET", endpoint, params=params, headers=headers)
    
    def _post(
        self,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> requests.Response:
        """Make POST request."""
        return self._make_request("POST", endpoint, params=params, data=data, headers=headers)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get client statistics."""
        return self._stats.copy()
    
    def __enter__(self) -> "BaseAPIClient":
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager exit."""
        self.close()
    
    def close(self) -> None:
        """Close the session."""
        self.session.close()
