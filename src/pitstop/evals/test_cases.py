"""
Standard test cases for evaluating code migrations.
"""

from typing import List, Dict, Any


COBOL_TO_PYTHON_TEST_CASES: List[Dict[str, Any]] = [
    {
        "name": "simple_hello_world",
        "source_language": "COBOL",
        "target_language": "Python",
        "legacy_code": """       IDENTIFICATION DIVISION.
       PROGRAM-ID. HELLO.
       PROCEDURE DIVISION.
           DISPLAY 'Hello, World!'.
           STOP RUN.""",
        "expected_output": "Hello, World!\n",
        "min_score": 0.9,
    },
    {
        "name": "simple_arithmetic",
        "source_language": "COBOL",
        "target_language": "Python",
        "legacy_code": """       IDENTIFICATION DIVISION.
       PROGRAM-ID. CALC.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 NUM1 PIC 9(3) VALUE 100.
       01 NUM2 PIC 9(3) VALUE 50.
       01 RESULT PIC 9(4).
       PROCEDURE DIVISION.
           ADD NUM1 TO NUM2 GIVING RESULT.
           DISPLAY 'Result: ' RESULT.
           STOP RUN.""",
        "expected_output": "Result: 0150\n",
        "min_score": 0.8,
    },
    {
        "name": "conditional_logic",
        "source_language": "COBOL",
        "target_language": "Python",
        "legacy_code": """       IDENTIFICATION DIVISION.
       PROGRAM-ID. CHECKAGE.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 AGE PIC 99 VALUE 25.
       PROCEDURE DIVISION.
           IF AGE >= 18
               DISPLAY 'Adult'
           ELSE
               DISPLAY 'Minor'
           END-IF.
           STOP RUN.""",
        "expected_output": "Adult\n",
        "min_score": 0.8,
    },
    {
        "name": "loop_iteration",
        "source_language": "COBOL",
        "target_language": "Python",
        "legacy_code": """       IDENTIFICATION DIVISION.
       PROGRAM-ID. COUNTER.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 COUNTER PIC 9 VALUE 1.
       PROCEDURE DIVISION.
           PERFORM UNTIL COUNTER > 5
               DISPLAY 'Count: ' COUNTER
               ADD 1 TO COUNTER
           END-PERFORM.
           STOP RUN.""",
        "expected_output": "Count: 1\nCount: 2\nCount: 3\nCount: 4\nCount: 5\n",
        "min_score": 0.8,
    },
    {
        "name": "string_manipulation",
        "source_language": "COBOL",
        "target_language": "Python",
        "legacy_code": """       IDENTIFICATION DIVISION.
       PROGRAM-ID. STRTEST.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 FIRST-NAME PIC X(10) VALUE 'John'.
       01 LAST-NAME PIC X(10) VALUE 'Doe'.
       01 FULL-NAME PIC X(21).
       PROCEDURE DIVISION.
           STRING FIRST-NAME DELIMITED BY SPACE
                  SPACE
                  LAST-NAME DELIMITED BY SPACE
                  INTO FULL-NAME
           END-STRING.
           DISPLAY FULL-NAME.
           STOP RUN.""",
        "expected_output": "John Doe\n",
        "min_score": 0.7,
    },
]


def get_test_suite(name: str = "cobol_to_python") -> List[Dict[str, Any]]:
    """Get a named test suite.

    Args:
        name: Test suite name

    Returns:
        List of test cases
    """
    suites = {
        "cobol_to_python": COBOL_TO_PYTHON_TEST_CASES,
    }

    return suites.get(name, [])
