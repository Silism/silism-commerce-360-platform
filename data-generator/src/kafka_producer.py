import json
import logging
from typing import Dict, Any, List, Optional
from kafka import KafkaProducer
from kafka.errors import KafkaError
import time

logger = logging.getLogger(__name__)

class KafkaEventProducer:
    def __init__(self, bootstrap_servers: str = 'kafka:29092', max_retries: int = 3):
        self.bootstrap_servers = bootstrap_servers
        self.max_retries = max_retries
        self.producer = None
        self._initialize_producer()

    def _initialize_producer(self) -> None:
        """Initialize the Kafka producer with proper configuration."""
        try:
            self.producer = KafkaProducer(
                bootstrap_servers=self.bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                acks='all',
                retries=3,
                max_in_flight_requests_per_connection=1,
                request_timeout_ms=10000,  # 10 seconds timeout
                api_version_auto_timeout_ms=30000  # 30 seconds for API version check
            )
            logger.info(f"Kafka producer initialized for {self.bootstrap_servers}")
        except Exception as e:
            logger.error(f"Failed to initialize Kafka producer: {e}")
            raise

    def send_event(self, topic: str, event: Dict[str, Any]) -> bool:
        """
        Send a single event to the specified Kafka topic with retry logic.
        
        Args:
            topic: Kafka topic to send the event to
            event: Event data as a dictionary
            
        Returns:
            bool: True if the event was sent successfully, False otherwise
        """
        if not self.producer:
            logger.error("Kafka producer not initialized")
            return False

        for attempt in range(self.max_retries):
            try:
                future = self.producer.send(topic, value=event)
                # Wait for the send to complete with a timeout
                future.get(timeout=10.0)
                return True
            except KafkaError as ke:
                logger.warning(f"Attempt {attempt + 1} failed for topic {topic}: {ke}")
                if attempt == self.max_retries - 1:
                    logger.error(f"Failed to send event after {self.max_retries} attempts: {ke}")
                    return False
                time.sleep(1 * (attempt + 1))  # Exponential backoff
            except Exception as e:
                logger.error(f"Unexpected error sending event to {topic}: {e}")
                return False
        return False

    def send_web_events(self, web_events: List[Dict[str, Any]]) -> None:
        """Send web events to Kafka with batch processing"""
        success_count = 0
        for event in web_events:
            try:
                event_data = {
                    'event_type': event['event_type'],
                    'event_id': event['event_id'],
                    'session_id': event['session_id'],
                    'customer_id': event['customer_id'],
                    'page_url': event.get('page_url', ''),
                    'referrer_url': event.get('referrer_url', ''),
                    'device_type': event.get('device_type', ''),
                    'browser': event.get('browser', ''),
                    'ip_address': event.get('ip_address', ''),
                    'properties': event['properties'],
                    'event_timestamp': event['event_timestamp'].isoformat() if hasattr(event['event_timestamp'], 'isoformat') 
                                    else event['event_timestamp']
                }
                if self.send_event('web_events', event_data):
                    success_count += 1
            except Exception as e:
                logger.error(f"Error processing web event {event.get('event_id')}: {e}")
        
        total = len(web_events)
        if success_count < total:
            logger.warning(f"Sent {success_count} out of {total} web events successfully")

    def flush(self) -> None:
        """Flush any pending messages to Kafka"""
        if self.producer:
            try:
                self.producer.flush(timeout=10.0)
                logger.info("Kafka producer flushed successfully")
            except Exception as e:
                logger.error(f"Error flushing Kafka producer: {e}")

    def close(self) -> None:
        """Properly close the Kafka producer"""
        if self.producer:
            try:
                # Flush any pending messages with a reasonable timeout
                self.producer.flush(timeout=10.0)
                self.producer.close(timeout=5.0)
                logger.info("Kafka producer closed successfully")
            except Exception as e:
                logger.error(f"Error closing Kafka producer: {e}")
            finally:
                self.producer = None

    def __del__(self):
        """Destructor to ensure producer is properly closed"""
        self.close()