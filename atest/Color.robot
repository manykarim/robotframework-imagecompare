*** Settings ***
Documentation       Colour changes that keep the brightness.
Library             ImageCompare
Library             resources/ColorFixtures.py
Suite Setup         Create Fixtures


*** Test Cases ***
Colour Only Change Is Detected
    Run Keyword And Expect Error    The compared images are different.
    ...    Compare Images    ${RED}    ${GREEN}

Colour Check Can Be Disabled
    Compare Images    ${RED}    ${GREEN}    check_color=False


*** Keywords ***
Create Fixtures
    ${red}    ${green}=    Create Red Green Pair    ${OUTPUT DIR}${/}color-fixtures
    Set Suite Variable    ${RED}    ${red}
    Set Suite Variable    ${GREEN}    ${green}
