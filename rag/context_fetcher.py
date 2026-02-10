"""
PDF Context Fetcher

This module provides the ContextFetcher class which extracts text from PDFs
based on page ranges defined in the hierarchical document index.

The fetcher works by:
1. Loading the JSON index structure
2. Looking up page ranges for requested nodes
3. Extracting text from each page in the range
4. Returning context as a list of separate items (one per node)

Example:
    fetcher = ContextFetcher(
        index_path="results/test2_structure.json",
        pdf_path="test2.pdf"
    )
    
    context_list = fetcher.fetch(["section_3", "subsection_3_1"])
    # Returns: [
    #   "## Section: Inflation Analysis (Pages 12-14)\n--- Page 12 ---\n...",
    #   "## Section: Food Inflation (Pages 15-16)\n--- Page 15 ---\n..."
    # ]
    
    node_info = fetcher.get_node_info(["section_3"])
"""

import json
import PyPDF2
from typing import List, Dict


class ContextFetcher:
    """
    Extracts PDF text based on node page ranges from a hierarchical index.
    
    This class provides methods to:
    - Fetch context from multiple nodes (returns list, one per node)
    - Get metadata about retrieved nodes
    
    The class works with 1-indexed page numbers (user-friendly) but
    internally converts to 0-indexed for PyPDF2.
    
    Attributes:
        pdf_path: Path to the source PDF file.
        index: The loaded JSON index structure.
        node_map: Flattened mapping of node_id -> node data.
    
    Args:
        index_path: Path to the JSON index file.
        pdf_path: Path to the PDF file.
    
    Raises:
        FileNotFoundError: If the index or PDF file doesn't exist.
    """
    
    def __init__(self, index_path: str, pdf_path: str):
        """
        Initialize the context fetcher.
        
        Loads the index file and PDF, then builds a node map for lookups.
        """
        self.pdf_path = pdf_path
        
        with open(index_path, 'r') as f:
            self.index = json.load(f)
        
        self.node_map = self._build_node_map(self.index['structure'])
    
    def _build_node_map(
        self, 
        nodes: List[dict], 
        result: dict = None
    ) -> Dict[str, dict]:
        """
        Recursively flatten the tree into a node_id -> node mapping.
        
        Args:
            nodes: List of nodes to process.
            result: Accumulator dictionary (used for recursion).
        
        Returns:
            Dictionary mapping node_id to node data.
        """
        if result is None:
            result = {}
        
        for node in nodes:
            if 'node_id' in node:
                result[node['node_id']] = {
                    'title': node.get('title', ''),
                    'start_index': node.get('start_index'),
                    'end_index': node.get('end_index'),
                    'summary': node.get('summary', '')
                }
            if 'nodes' in node:
                self._build_node_map(node['nodes'], result)
        
        return result
    
    def _get_page_text(self, start_page: int, end_page: int) -> str:
        """
        Extract text from a range of PDF pages.
        
        Uses 1-indexed page numbers for consistency with the index.
        Includes page markers in the output for reference.
        
        Args:
            start_page: Starting page number (1-indexed).
            end_page: Ending page number (1-indexed, inclusive).
        
        Returns:
            String containing extracted text with page markers.
        
        Example:
            >>> text = fetcher._get_page_text(1, 3)
            >>> print(text)
            \n--- Page 1 ---\n
            [Page 1 text...]
            \n--- Page 2 ---\n
            [Page 2 text...]
        """
        pdf_reader = PyPDF2.PdfReader(self.pdf_path)
        text = ""
        
        for page_num in range(start_page - 1, min(end_page, len(pdf_reader.pages))):
            page = pdf_reader.pages[page_num]
            page_text = page.extract_text() or ""
            text += f"\n--- Page {page_num + 1} ---\n{page_text}"
        
        return text
    
    def fetch(self, node_ids: List[str]) -> List[str]:
        """
        Fetch context from selected nodes.
        
        Returns a list of context strings, one per node.
        Each context item includes the section header and page text.
        
        Args:
            node_ids: List of node IDs to fetch context for.
        
        Returns:
            List of context strings (one per node).
            Returns empty list if no valid node IDs provided.
        
        Example:
            >>> context_list = fetcher.fetch(["section_3", "subsection_3_1"])
            >>> print(len(context_list))
            2
            >>> print(context_list[0][:100])
            ## Section: Inflation Analysis (Pages 12-14)
            --- Page 12 ---
            [Text from page 12...]
        """
        if not node_ids:
            return []
        
        context_parts = []
        
        for node_id in node_ids:
            if node_id not in self.node_map:
                continue
            
            node = self.node_map[node_id]
            start = node.get('start_index')
            end = node.get('end_index')
            
            if start is None or end is None:
                continue
            
            title = node.get('title', 'Untitled')
            text = self._get_page_text(start, end)
            
            context_parts.append(
                f"## Section: {title} (Pages {start}-{end})\n{text}"
            )
        
        return context_parts
    
    def get_node_info(self, node_ids: List[str]) -> List[dict]:
        """
        Get metadata for retrieved nodes.
        
        Useful for debugging and for including in response metadata.
        
        Args:
            node_ids: List of node IDs to get info for.
        
        Returns:
            List of dictionaries containing node_id, title, and pages.
        
        Example:
            >>> info = fetcher.get_node_info(["section_3"])
            >>> print(info)
            [{'node_id': 'section_3', 'title': 'Inflation Analysis', 'pages': '12-14'}]
        """
        return [
            {
                "node_id": nid,
                "title": self.node_map[nid]['title'],
                "pages": f"{self.node_map[nid]['start_index']}-{self.node_map[nid]['end_index']}"
            }
            for nid in node_ids if nid in self.node_map
        ]
