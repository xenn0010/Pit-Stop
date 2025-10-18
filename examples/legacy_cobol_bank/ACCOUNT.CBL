      *****************************************************************
      * LEGACY COBOL BANKING SYSTEM - ACCOUNT MANAGEMENT MODULE
      * WRITTEN IN 1982, LAST MODIFIED 1995
      * RUNS ON IBM MAINFRAME OS/390
      *****************************************************************
       IDENTIFICATION DIVISION.
       PROGRAM-ID. ACCOUNT-MGMT.
       AUTHOR. LEGACY-SYSTEMS-INC.

       ENVIRONMENT DIVISION.
       CONFIGURATION SECTION.
       SOURCE-COMPUTER. IBM-370.
       OBJECT-COMPUTER. IBM-370.

       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT ACCOUNT-FILE ASSIGN TO 'ACCTMAST'
               ORGANIZATION IS INDEXED
               ACCESS MODE IS RANDOM
               RECORD KEY IS ACCT-NUMBER
               FILE STATUS IS WS-FILE-STATUS.

       DATA DIVISION.
       FILE SECTION.
       FD  ACCOUNT-FILE.
       01  ACCOUNT-RECORD.
           05 ACCT-NUMBER           PIC 9(10).
           05 ACCT-NAME             PIC X(30).
           05 ACCT-TYPE             PIC X(1).
              88 CHECKING           VALUE 'C'.
              88 SAVINGS            VALUE 'S'.
           05 ACCT-BALANCE          PIC S9(9)V99 COMP-3.
           05 ACCT-INTEREST-RATE    PIC 9V999 COMP-3.
           05 ACCT-OPEN-DATE        PIC 9(8).
           05 ACCT-STATUS           PIC X(1).
              88 ACTIVE             VALUE 'A'.
              88 CLOSED             VALUE 'C'.
              88 FROZEN             VALUE 'F'.
           05 ACCT-LAST-TRANS       PIC 9(8).

       WORKING-STORAGE SECTION.
       01  WS-FILE-STATUS           PIC XX.
       01  WS-TRANSACTION-AMOUNT    PIC S9(9)V99 COMP-3.
       01  WS-NEW-BALANCE           PIC S9(9)V99 COMP-3.
       01  WS-RETURN-CODE           PIC 99.
           88 SUCCESS               VALUE 0.
           88 ACCOUNT-NOT-FOUND     VALUE 1.
           88 INSUFFICIENT-FUNDS    VALUE 2.
           88 ACCOUNT-FROZEN        VALUE 3.

       PROCEDURE DIVISION.
       MAIN-LOGIC.
           PERFORM INITIALIZE-SYSTEM
           PERFORM PROCESS-TRANSACTIONS UNTIL END-OF-DAY
           PERFORM CLEANUP-SYSTEM
           STOP RUN.

       INITIALIZE-SYSTEM.
           OPEN I-O ACCOUNT-FILE
           IF WS-FILE-STATUS NOT = '00'
               DISPLAY 'ERROR OPENING ACCOUNT FILE'
               STOP RUN
           END-IF.

       PROCESS-TRANSACTIONS.
           ACCEPT WS-TRANSACTION-AMOUNT FROM CONSOLE
           PERFORM VALIDATE-TRANSACTION
           IF SUCCESS
               PERFORM UPDATE-BALANCE
               PERFORM WRITE-AUDIT-LOG
           END-IF.

       VALIDATE-TRANSACTION.
           IF ACCT-STATUS = 'F'
               MOVE 3 TO WS-RETURN-CODE
           ELSE IF ACCT-STATUS = 'C'
               MOVE 1 TO WS-RETURN-CODE
           ELSE
               MOVE 0 TO WS-RETURN-CODE
           END-IF.

       UPDATE-BALANCE.
           COMPUTE WS-NEW-BALANCE = ACCT-BALANCE + WS-TRANSACTION-AMOUNT
           IF WS-NEW-BALANCE < 0
               MOVE 2 TO WS-RETURN-CODE
           ELSE
               MOVE WS-NEW-BALANCE TO ACCT-BALANCE
               REWRITE ACCOUNT-RECORD
           END-IF.

       WRITE-AUDIT-LOG.
           DISPLAY 'TRANSACTION PROCESSED: ' ACCT-NUMBER
                   ' AMOUNT: ' WS-TRANSACTION-AMOUNT
                   ' NEW BALANCE: ' ACCT-BALANCE.

       CLEANUP-SYSTEM.
           CLOSE ACCOUNT-FILE.
