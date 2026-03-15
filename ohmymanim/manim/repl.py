"""REPL loop for Manim error fixing with context propagation."""

import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class ErrorType(Enum):
    """Classification of Manim errors."""
    SYNTAX = "syntax"
    IMPORT = "import"
    RUNTIME = "runtime"
    ANTI_OVERLAP = "anti_overlap"
    TIMING = "timing"
    UNKNOWN = "unknown"


@dataclass
class REPLAttempt:
    """Record of a single REPL attempt."""
    iteration: int
    code: str
    error: Optional[str]
    error_type: Optional[ErrorType]
    fixed_code: Optional[str] = None
    success: bool = False


@dataclass
class REPLContext:
    """Context propagated through REPL iterations."""
    original_code: str
    attempts: List[REPLAttempt] = field(default_factory=list)
    error_history: List[str] = field(default_factory=list)
    fixed_patterns: List[str] = field(default_factory=list)
    
    def add_attempt(self, attempt: REPLAttempt) -> None:
        """Add an attempt to history."""
        self.attempts.append(attempt)
        if attempt.error:
            self.error_history.append(attempt.error)
        if attempt.fixed_code:
            # Extract patterns from fixes
            patterns = self._extract_patterns(attempt.fixed_code)
            self.fixed_patterns.extend(patterns)
    
    def _extract_patterns(self, code: str) -> List[str]:
        """Extract reusable patterns from fixed code."""
        patterns = []
        # Extract common fixes
        if "FadeOut" in code:
            patterns.append("fade_out")
        if ".to_edge(" in code:
            patterns.append("positioning")
        if "run_time=" in code:
            patterns.append("timing")
        return patterns


class ManimREPL:
    """REPL loop for fixing Manim compilation errors.
    
    Features:
    - Up to 5 max iterations
    - Error classification (syntax, import, runtime, anti-overlap)
    - Context propagation from previous attempts
    - Checkpoint decision logic (continue/fix/abort)
    """
    
    def __init__(
        self,
        llm: Any = None,
        max_attempts: int = 5,
        auto_fix: bool = True
    ):
        """Initialize REPL.
        
        Args:
            llm: LLM provider
            max_attempts: Maximum fix attempts (default 5)
            auto_fix: Automatically attempt fixes (default True)
        """
        self.llm = llm
        self.max_attempts = max_attempts
        self.auto_fix = auto_fix
    
    async def fix_and_compile(
        self,
        code: str,
        compile_func,
        *compile_args,
        **compile_kwargs
    ) -> Tuple[Optional[str], Optional[str], REPLContext]:
        """Fix code errors and recompile.
        
        Args:
            code: Initial Manim code
            compile_func: Function to compile code
            *compile_args: Arguments for compile function
            **compile_kwargs: Keyword arguments for compile function
            
        Returns:
            Tuple of (video_path, error, context)
        """
        context = REPLContext(original_code=code)
        current_code = code
        
        for iteration in range(self.max_attempts):
            logger.info(f"REPL iteration {iteration + 1}/{self.max_attempts}")
            
            # Try to compile
            video_path, error = compile_func(
                current_code,
                *compile_args,
                **compile_kwargs
            )
            
            # Classify the error
            error_type = self._classify_error(error) if error else None
            
            attempt = REPLAttempt(
                iteration=iteration + 1,
                code=current_code,
                error=error,
                error_type=error_type,
                success=video_path is not None
            )
            context.add_attempt(attempt)
            
            if video_path:
                logger.info(f"Compilation succeeded on attempt {iteration + 1}")
                return video_path, None, context
            
            # Decision: continue, fix, or abort
            decision = self._decide_next_step(error, error_type, context)
            
            if decision == "abort":
                logger.warning("REPL aborted due to unrecoverable error")
                return None, f"Aborted after {iteration + 1} attempts: {error}", context
            
            if decision == "continue":
                # Try to fix if auto_fix is enabled
                if self.auto_fix and self.llm:
                    logger.info(f"Attempting fix for {error_type.value if error_type else 'unknown'} error")
                    current_code = await self._fix_code(current_code, error, error_type, context)
                    
                    if not current_code:
                        logger.error("LLM failed to provide fix")
                        return None, "LLM fix failed", context
                else:
                    # No LLM available, can't fix
                    logger.warning("No LLM available for fixing")
                    return None, f"Compilation failed: {error}", context
        
        return None, f"Failed after {self.max_attempts} attempts", context
    
    def _classify_error(self, error: str) -> ErrorType:
        """Classify the error type.
        
        Args:
            error: Error message
            
        Returns:
            ErrorType classification
        """
        if not error:
            return ErrorType.UNKNOWN
        
        error_lower = error.lower()
        
        # Syntax errors
        if "syntaxerror" in error_lower or "invalid syntax" in error_lower:
            return ErrorType.SYNTAX
        
        # Import errors
        if "importerror" in error_lower or "modulenotfounderror" in error_lower:
            return ErrorType.IMPORT
        
        # Anti-overlapping errors
        if any(word in error_lower for word in ["overlap", "collision", "position", "buff"]):
            return ErrorType.ANTI_OVERLAP
        
        # Timing errors
        if "timeout" in error_lower or "duration" in error_lower:
            return ErrorType.TIMING
        
        # Runtime errors
        if "exception" in error_lower or "error" in error_lower:
            return ErrorType.RUNTIME
        
        return ErrorType.UNKNOWN
    
    def _decide_next_step(
        self,
        error: Optional[str],
        error_type: Optional[ErrorType],
        context: REPLContext
    ) -> str:
        """Decide the next action based on error.
        
        Args:
            error: Error message
            error_type: Classified error type
            context: REPL context
            
        Returns:
            Decision: "continue", "fix", or "abort"
        """
        if not error:
            return "abort"
        
        # Abort on syntax errors after 2 attempts (likely fundamental issue)
        syntax_failures = sum(
            1 for a in context.attempts 
            if a.error_type == ErrorType.SYNTAX and not a.success
        )
        if syntax_failures >= 2:
            logger.warning("Too many syntax errors, aborting")
            return "abort"
        
        # Abort on import errors (missing dependencies)
        if error_type == ErrorType.IMPORT:
            logger.warning("Import error, cannot fix automatically")
            return "abort"
        
        # Continue for other errors
        return "continue"
    
    async def _fix_code(
        self,
        code: str,
        error: str,
        error_type: Optional[ErrorType],
        context: REPLContext
    ) -> Optional[str]:
        """Fix code using LLM with context propagation.
        
        Args:
            code: Code with error
            error: Error message
            error_type: Classified error type
            context: REPL context with history
            
        Returns:
            Fixed code or None
        """
        if not self.llm:
            return None
        
        # Build context from previous attempts
        context_summary = self._build_context_summary(context)
        
        # Build error-specific instructions
        error_instructions = self._get_error_instructions(error_type)
        
        fix_prompt = f"""Fix this Manim code error.

ERROR TYPE: {error_type.value if error_type else 'unknown'}
{error_instructions}

ERROR:
{error}

CODE:
{code}

{context_summary}

CRITICAL RULES:
1. Use Scene class (not MovingCameraScene or ThreeDScene)
2. Use basic colors: WHITE, BLACK, RED, GREEN, BLUE, YELLOW, PURPLE, ORANGE, PINK, GRAY
3. NEVER use color variants like RED_A, ORANGE_D
4. ALWAYS FadeOut previous elements before showing new ones
5. For long text, use Paragraph() with width=11
6. For short text, use Text() with font_size=24-48
7. NEVER create empty Text('') or Paragraph('')
8. Use .to_edge() with buff=0.5 or higher to prevent overlapping

Output just the fixed Python code, no explanations."""
        
        try:
            response = self.llm.chat_completion(
                messages=[
                    {"role": "system", "content": "You are a Manim expert. Fix code errors efficiently."},
                    {"role": "user", "content": fix_prompt}
                ],
                temperature=0.3,  # Lower temperature for fixes
                max_tokens=2000
            )
            
            # Extract code from response
            fixed_code = self._extract_code(response)
            
            if fixed_code:
                # Log the attempt
                logger.info(f"LLM provided fix for {error_type.value if error_type else 'unknown'} error")
            
            return fixed_code
            
        except Exception as e:
            logger.error(f"LLM fix failed: {e}")
            return None
    
    def _build_context_summary(self, context: REPLContext) -> str:
        """Build context summary from previous attempts.
        
        Args:
            context: REPL context
            
        Returns:
            Context summary string
        """
        if not context.attempts:
            return ""
        
        summary_parts = ["PREVIOUS ATTEMPTS:"]
        
        for attempt in context.attempts[-3:]:  # Last 3 attempts
            if attempt.error:
                summary_parts.append(f"- Attempt {attempt.iteration}: {attempt.error_type.value if attempt.error_type else 'unknown'} - {attempt.error[:100]}")
        
        if context.fixed_patterns:
            summary_parts.append(f"Patterns already fixed: {', '.join(set(context.fixed_patterns))}")
        
        return "\n".join(summary_parts)
    
    def _get_error_instructions(self, error_type: Optional[ErrorType]) -> str:
        """Get error-specific fix instructions.
        
        Args:
            error_type: Error type
            
        Returns:
            Instructions string
        """
        instructions = {
            ErrorType.SYNTAX: "Fix the Python syntax error. Check parentheses, brackets, quotes.",
            ErrorType.IMPORT: "The import failed. Check if the module exists and is properly imported.",
            ErrorType.RUNTIME: "Fix the runtime error. Check variable names and method calls.",
            ErrorType.ANTI_OVERLAP: "CRITICAL: Elements are overlapping! Use .to_edge() with buff=0.5+ and FadeOut before new elements.",
            ErrorType.TIMING: "Check animation timing. Ensure run_time and wait() durations are valid.",
            ErrorType.UNKNOWN: "Debug and fix the error."
        }
        
        default_instruction = instructions.get(ErrorType.UNKNOWN, "Debug and fix the error.")
        if error_type is None:
            return default_instruction
        return instructions.get(error_type, default_instruction)
    
    def _extract_code(self, response: str) -> Optional[str]:
        """Extract code from LLM response.
        
        Args:
            response: LLM response
            
        Returns:
            Extracted code or None
        """
        # Try code block
        match = re.search(r'```python\n?(.*?)```', response, re.DOTALL)
        if match:
            return match.group(1)
        
        # Try just the response
        if "class" in response and "Scene" in response:
            return response
        
        return None


class CheckpointDecision:
    """Decision logic for REPL checkpoints."""
    
    @staticmethod
    def should_continue(
        error_type: Optional[ErrorType],
        attempt_number: int,
        max_attempts: int
    ) -> bool:
        """Determine if REPL should continue.
        
        Args:
            error_type: Current error type
            attempt_number: Current attempt number
            max_attempts: Maximum attempts
            
        Returns:
            True if should continue
        """
        # Already at max
        if attempt_number >= max_attempts:
            return False
        
        # Can't recover from import errors
        if error_type == ErrorType.IMPORT:
            return False
        
        # Too many syntax errors
        if error_type == ErrorType.SYNTAX and attempt_number >= 2:
            return False
        
        return True
    
    @staticmethod
    def should_checkpoint(attempt_number: int) -> bool:
        """Determine if checkpoint should be triggered.
        
        Args:
            attempt_number: Current attempt number
            
        Returns:
            True if should checkpoint
        """
        # Checkpoint every 2 attempts
        return attempt_number > 0 and attempt_number % 2 == 0
