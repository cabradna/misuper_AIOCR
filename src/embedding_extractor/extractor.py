"""
Semantic embedding-based field extraction.

Orchestrates the full extraction pipeline:
1. Chunk document into paragraphs
2. Embed chunks using Jina model
3. For each field: retrieve top-k chunks by similarity
4. Sequential extraction: try top-1, then top-2, then top-3
5. Return extracted values
"""

import json
import logging
from pathlib import Path
from typing import Any

import yaml
from openai import OpenAI

from .chunker import split_paragraphs
from .embeddings import EmbeddingModel
from .retriever import ChunkRetriever

logger = logging.getLogger("embedding_extractor.extractor")


class SemanticExtractor:
    """Extract fields using semantic embedding retrieval."""

    def __init__(self, config_path: Path | None = None):
        """
        Initialize extractor.

        Args:
            config_path: Path to config.yaml. Defaults to src/config.yaml.
        """
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config.yaml"

        self.config = self._load_config(config_path)
        self.embedding_model = EmbeddingModel()
        self.llm_client = self._init_llm_client()

        # Statistics tracking
        self.stats = {
            "total_llm_calls": 0,
            "fields_found_at_rank": {1: 0, 2: 0, 3: 0},
            "fields_not_found": 0,
        }

    def _load_config(self, path: Path) -> dict:
        """Load configuration from YAML file."""
        logger.info(f"Loading config from {path}")
        with open(path) as f:
            return yaml.safe_load(f)

    def _init_llm_client(self) -> OpenAI:
        """Initialize OpenAI-compatible LLM client."""
        base_url = self.config["llm"]["base_url"]
        logger.info(f"Initializing LLM client: {base_url}")
        return OpenAI(base_url=base_url, api_key="not-needed")

    def extract(self, document_text: str, schema: dict) -> dict[str, Any]:
        """
        Extract all fields from document.

        Args:
            document_text: Full document text
            schema: JSON schema with field definitions

        Returns:
            Dict mapping field names to extracted values
        """
        # Reset stats
        self.stats = {
            "total_llm_calls": 0,
            "fields_found_at_rank": {1: 0, 2: 0, 3: 0},
            "fields_not_found": 0,
        }

        # Step 1: Chunk document
        chunks = split_paragraphs(document_text)
        logger.info(f"Split document into {len(chunks)} paragraphs")

        # Step 2: Embed chunks
        chunk_embeddings = self.embedding_model.encode(chunks)
        logger.info(f"Embedded chunks: shape {chunk_embeddings.shape}")

        # Step 3: Create retriever
        retriever = ChunkRetriever(chunks, chunk_embeddings)

        # Step 4: Extract each field
        results = {}
        for field_name, field_def in schema["properties"].items():
            value = self._extract_field(field_name, field_def, retriever)
            results[field_name] = value

        # Log final stats
        logger.info(f"Extraction complete. Stats: {self.stats}")

        return results

    def _extract_field(
        self,
        field_name: str,
        field_def: dict,
        retriever: ChunkRetriever,
    ) -> Any:
        """
        Extract a single field using sequential retrieval.

        Try top-1 chunk first, then top-2, then top-3.
        Return None if not found after max_attempts.
        """
        description = field_def.get("description", field_name)
        max_attempts = self.config["retrieval"]["max_attempts"]

        # Embed field description
        field_embedding = self.embedding_model.encode([description])

        # Get top-k chunks
        top_chunks = retriever.get_top_k(
            field_embedding, self.embedding_model, k=max_attempts
        )

        # Sequential extraction with early exit
        for rank, chunk in enumerate(top_chunks, start=1):
            logger.debug(
                f"Trying chunk {rank}/{max_attempts} for {field_name} "
                f"(score={chunk.score:.3f}, para={chunk.index})"
            )

            value = self._llm_extract(field_name, description, chunk.text)
            self.stats["total_llm_calls"] += 1

            if value is not None:
                logger.info(f"Field {field_name}: found at rank {rank} = {value}")
                self.stats["fields_found_at_rank"][rank] += 1
                return value

        logger.info(f"Field {field_name}: not found after {max_attempts} attempts")
        self.stats["fields_not_found"] += 1
        return None

    def _llm_extract(
        self,
        field_name: str,
        description: str,
        chunk_text: str,
    ) -> Any:
        """
        Ask LLM to extract field from chunk.

        Returns extracted value or None if not found.
        """
        prompt = self._build_prompt(field_name, description, chunk_text)

        try:
            response = self.llm_client.chat.completions.create(
                model=self.config["llm"]["model"],
                messages=[{"role": "user", "content": prompt}],
                temperature=self.config["llm"]["temperature"],
                max_tokens=self.config["llm"]["max_tokens"],
            )

            result_text = response.choices[0].message.content or ""
            result_text = result_text.strip()

            logger.debug(f"LLM response for {field_name}: {result_text[:100]}")

            return self._parse_result(result_text)

        except Exception as e:
            logger.error(f"LLM call failed for {field_name}: {e}")
            return None

    def _build_prompt(
        self,
        field_name: str,
        description: str,
        chunk_text: str,
    ) -> str:
        """Build extraction prompt in Spanish."""
        return f"""Extrae el valor del campo "{field_name}" del siguiente texto.

Campo: {field_name}
Descripción: {description}

Texto:
{chunk_text}

Instrucciones:
- Si el valor está presente en el texto, responde SOLO con el valor extraído.
- Si el valor NO está presente en el texto, responde exactamente: null
- No agregues explicaciones ni texto adicional.

Respuesta:"""

    def _parse_result(self, result_text: str) -> Any:
        """Parse LLM result, returning None for 'null' responses."""
        # Clean up the response
        result = result_text.strip().lower()

        # Check for null indicators
        null_indicators = ["null", "none", "no encontrado", "no presente", "n/a", ""]
        if result in null_indicators:
            return None

        # Try to parse as JSON (for numbers, booleans)
        try:
            return json.loads(result_text.strip())
        except json.JSONDecodeError:
            # Return as string
            return result_text.strip()
