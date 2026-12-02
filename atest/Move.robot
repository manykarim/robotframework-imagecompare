*** Settings ***
Documentation       move_tolerance.
Library             ImageCompare
Library             resources/MoveFixtures.py
Suite Setup         Create Fixtures


*** Test Cases ***
Moved Content Within Tolerance Passes
    Compare Images    ${PAGES}[reference]    ${PAGES}[moved]    move_tolerance=3

Moved Content Beyond Tolerance Fails
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${PAGES}[reference]    ${PAGES}[moved]    move_tolerance=1

Style Change In Place Is Not Accepted As Movement
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${PAGES}[reference]    ${PAGES}[fill]    move_tolerance=5
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${PAGES}[reference]    ${PAGES}[border]    move_tolerance=5

Subtle Recolour Is Not Accepted As Movement
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${PAGES}[reference]    ${PAGES}[recolour]    move_tolerance=3


*** Keywords ***
Create Fixtures
    ${pages}=    Create Move Fixtures    ${OUTPUT DIR}${/}move-fixtures
    Set Suite Variable    ${PAGES}    ${pages}
