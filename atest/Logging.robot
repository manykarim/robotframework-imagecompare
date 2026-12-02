*** Settings ***
Documentation       What Compare Images writes to the log.
Library             ImageCompare
Library             OperatingSystem
Library             resources/LoggingFixtures.py

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata
${SCREENSHOTS}      ${OUTPUT DIR}${/}screenshots


*** Test Cases ***
Invalid screenshot format is rejected
    Run Keyword And Expect Error    *screenshot_format*gif*
    ...    Import Library    ImageCompare    screenshot_format=gif

Different sizes log one padded side-by-side image
    ${crop}=    Create Cropped Copy    ${TESTDATA}/Beach_left.jpg    ${OUTPUT DIR}${/}logging-fixtures${/}crop.png    300    200
    Create Directory    ${SCREENSHOTS}
    ${before}=    Count Files In Directory    ${SCREENSHOTS}
    Run Keyword And Expect Error    The compared images have different dimensions*
    ...    Compare Images    ${TESTDATA}/Beach_left.jpg    ${crop}
    ${after}=    Count Files In Directory    ${SCREENSHOTS}
    Should Be Equal As Integers    ${after}    ${before + 1}
