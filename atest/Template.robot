*** Settings ***
Documentation       Image Should Contain Template.
Library             ImageCompare
Library             OperatingSystem
Library             resources/TemplateFixtures.py
Suite Setup         Create Templates

*** Variables ***
${TESTDATA}         ${CURDIR}${/}testdata
${IMAGE}            ${TESTDATA}/Beach_left.jpg


*** Test Cases ***
Template is found and its location returned
    ${match}=    Image Should Contain Template    ${IMAGE}    ${TEMPLATES}[exact]
    Should Be Equal As Integers    ${match}[pt1][0]    200
    Should Be Equal As Integers    ${match}[pt1][1]    120
    Should Be Equal As Integers    ${match}[pt2][0]    300
    Should Be True    ${match}[confidence] >= 0.999999

Missing template is reported
    Run Keyword And Expect Error    The Template was not found in the Image.*
    ...    Image Should Contain Template    ${IMAGE}    ${TEMPLATES}[foreign]

Cropped template is found
    ${match}=    Image Should Contain Template    ${IMAGE}    ${TEMPLATES}[bordered]
    ...    tpl_crop_x1=10    tpl_crop_y1=10    tpl_crop_x2=110    tpl_crop_y2=60
    Should Be Equal As Integers    ${match}[pt1][0]    200

Match is logged with take_screenshots
    Remove Directory    ${OUTPUT DIR}${/}template-screenshots    recursive=True
    Set Screenshot Dir    template-screenshots
    Image Should Contain Template    ${IMAGE}    ${TEMPLATES}[exact]    take_screenshots=True
    ${files}=    List Files In Directory    ${OUTPUT DIR}${/}template-screenshots    *_template_match.*
    Length Should Be    ${files}    1


*** Keywords ***
Create Templates
    ${templates}=    Create Template Fixtures    ${IMAGE}    ${OUTPUT DIR}${/}template-fixtures
    Set Suite Variable    ${TEMPLATES}    ${templates}
