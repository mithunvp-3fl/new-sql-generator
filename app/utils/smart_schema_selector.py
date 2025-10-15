"""
Smart Schema Selector - Intelligently selects relevant tables based on the question
"""

from typing import List, Dict, Any, Set
import re
from difflib import SequenceMatcher


class SmartSchemaSelector:
    """Intelligently selects relevant database tables based on natural language questions"""

    def __init__(self, all_tables: List[str]):
        """
        Initialize the smart selector with all available tables

        Args:
            all_tables: List of all table names in the database
        """
        self.all_tables = all_tables
        self.table_keywords = self._build_table_keywords()

    def _build_table_keywords(self) -> Dict[str, Set[str]]:
        """Build keywords for each table based on table name"""
        keywords = {}

        for table in self.all_tables:
            table_lower = table.lower()
            table_keywords = set()

            # Add the table name itself
            table_keywords.add(table_lower)

            # Split by underscores or camelCase
            parts = re.split(r'[_\s]+|(?=[A-Z])', table)
            for part in parts:
                if part:
                    table_keywords.add(part.lower())

            # Add singular/plural variations
            if table_lower.endswith('s'):
                table_keywords.add(table_lower[:-1])  # Remove 's' for singular
            else:
                table_keywords.add(table_lower + 's')  # Add 's' for plural

            # Add common variations
            if table_lower.endswith('ies'):
                table_keywords.add(table_lower[:-3] + 'y')  # categories -> category

            keywords[table] = table_keywords

        return keywords

    def _extract_question_keywords(self, question: str) -> Set[str]:
        """Extract meaningful keywords from the question"""
        # Convert to lowercase
        question_lower = question.lower()

        # Remove common SQL and question words
        stop_words = {
            'show', 'get', 'find', 'list', 'display', 'fetch', 'retrieve',
            'select', 'from', 'where', 'all', 'the', 'with', 'and', 'or',
            'count', 'sum', 'avg', 'max', 'min', 'total', 'number', 'of',
            'in', 'on', 'at', 'by', 'for', 'to', 'a', 'an', 'is', 'are',
            'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does',
            'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can',
            'me', 'my', 'their', 'his', 'her', 'its', 'our', 'your', 'them',
            'this', 'that', 'these', 'those', 'what', 'which', 'who', 'when',
            'how', 'why', 'give', 'tell', 'top'
        }

        # Extract words (alphanumeric only)
        words = re.findall(r'\b[a-z0-9]+\b', question_lower)

        # Filter out stop words
        keywords = {word for word in words if word not in stop_words and len(word) > 2}

        return keywords

    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """Calculate similarity between two strings"""
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()

    def select_relevant_tables(
        self,
        question: str,
        max_tables: int = 5,
        similarity_threshold: float = 0.6
    ) -> List[str]:
        """
        Select relevant tables based on the question

        Args:
            question: Natural language question
            max_tables: Maximum number of tables to return
            similarity_threshold: Minimum similarity score to consider a match

        Returns:
            List of relevant table names
        """
        # Extract keywords from question
        question_keywords = self._extract_question_keywords(question)

        if not question_keywords:
            # If no meaningful keywords, return all tables (better safe than sorry)
            return self.all_tables[:max_tables]

        # Score each table
        table_scores = {}

        for table in self.all_tables:
            score = 0
            table_keywords = self.table_keywords[table]

            # Direct keyword match (highest priority)
            for q_keyword in question_keywords:
                for t_keyword in table_keywords:
                    # Exact match
                    if q_keyword == t_keyword:
                        score += 10
                    # Contains match
                    elif q_keyword in t_keyword or t_keyword in q_keyword:
                        score += 5
                    # Similarity match
                    else:
                        similarity = self._calculate_similarity(q_keyword, t_keyword)
                        if similarity >= similarity_threshold:
                            score += similarity * 3

            # Check if question contains table name directly
            if table.lower() in question.lower():
                score += 20

            # Partial table name match
            for part in table.split('_'):
                if part.lower() in question.lower():
                    score += 8

            if score > 0:
                table_scores[table] = score

        # Sort by score and return top tables
        sorted_tables = sorted(table_scores.items(), key=lambda x: x[1], reverse=True)

        # If we have matches, return them
        if sorted_tables:
            selected = [table for table, score in sorted_tables[:max_tables]]
            return selected

        # If no matches found, return all tables (safer approach)
        # This prevents issues where the AI can't find the right tables
        return self.all_tables[:max_tables]

    def get_table_selection_info(self, question: str, selected_tables: List[str]) -> str:
        """Get information about table selection for logging/debugging"""
        question_keywords = self._extract_question_keywords(question)

        info = f"Question keywords: {', '.join(question_keywords)}\n"
        info += f"Selected tables: {', '.join(selected_tables)}\n"
        info += f"Total tables in database: {len(self.all_tables)}"

        return info


def select_tables_for_question(
    question: str,
    all_tables: List[str],
    max_tables: int = 5
) -> List[str]:
    """
    Convenience function to select tables for a question

    Args:
        question: Natural language question
        all_tables: List of all available table names
        max_tables: Maximum number of tables to select

    Returns:
        List of relevant table names
    """
    selector = SmartSchemaSelector(all_tables)
    return selector.select_relevant_tables(question, max_tables)
