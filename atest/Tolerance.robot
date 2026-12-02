*** Settings ***
Documentation       Pixel budgets.
Library             ImageCompare
Library             resources/ToleranceFixtures.py
Suite Setup         Create Fixtures


*** Test Cases ***
Pixel Budget Tolerates Small Change
    Compare Images    ${REFERENCE}    ${CANDIDATE}    max_diff_pixels=${CHANGED + 10}

Pixel Budget Exceeded Fails
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${REFERENCE}    ${CANDIDATE}    max_diff_pixels=10

Default Stays Strict
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${REFERENCE}    ${CANDIDATE}


*** Keywords ***
Create Fixtures
    ${reference}    ${candidate}    ${changed}=    Create Digit Change    ${OUTPUT DIR}${/}tolerance-fixtures
    Set Suite Variable    ${REFERENCE}    ${reference}
    Set Suite Variable    ${CANDIDATE}    ${candidate}
    Set Suite Variable    ${CHANGED}    ${changed}
