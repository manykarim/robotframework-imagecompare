*** Settings ***
Library    ImageCompare    AS    IC
Library    ImageCompare    show_diff=False    threshold=0.05    AS    STR
Library    OperatingSystem
Library    Collections

*** Variables ***
${T}     ${CURDIR}/../../../atest/testdata
${O}     ${CURDIR}/out


*** Test Cases ***
E01 Import booleans false given as string stay false
    ${lib}=    Get Library Instance    STR
    Should Not Be True    ${lib.show_diff}

E02 Import threshold given as string is used
    STR.Compare Images    ${T}/Beach_left.jpg    ${T}/Beach_right.jpg

E03 Per-call threshold
    IC.Compare Images    ${T}/Beach_left.jpg    ${T}/Beach_right.jpg    threshold=0.05

E04 Mask page as string like README
    IC.Compare Images    ${T}/Beach_left.png    ${T}/Beach_date.png    mask=[{"page": "1", "type": "area", "location": "top", "percent": 10}, {"page": "all", "type": "area", "location": "bottom", "percent": 10}]

E05 Mask as Robot dictionaries
    ${top}=    Create Dictionary    page=all    type=area    location=top    percent=10
    ${bottom}=    Create Dictionary    page=1    type=area    location=bottom    percent=10
    ${masks}=    Create List    ${top}    ${bottom}
    IC.Compare Images    ${T}/Beach_left.png    ${T}/Beach_date.png    mask=${masks}

E06 Mask shorthand
    IC.Compare Images    ${T}/Beach_left.png    ${T}/Beach_date.png    mask=top:10;bottom:10

E07 Missing placeholder file is a clear error
    Run Keyword And Expect Error    *Placeholder file does not exist*    IC.Compare Images    ${T}/Beach_left.png    ${T}/Beach_left.png    placeholder_file=/nonexistent.json

E08 Unknown mask type is a clear error
    Run Keyword And Expect Error    *Unsupported mask type*    IC.Compare Images    ${T}/Beach_left.png    ${T}/Beach_date.png    mask={"type": "areaa", "location": "top", "percent": 10}

E09 Reference run creates missing reference
    Remove Directory    ${TEMPDIR}/new_dir_x    recursive=True
    Set Test Variable    ${REFERENCE_RUN}    True
    IC.Compare Images    ${TEMPDIR}/new_dir_x/ref_missing.png    ${T}/Beach_left.png
    File Should Exist    ${TEMPDIR}/new_dir_x/ref_missing.png

E10 String False reference run does not overwrite
    Copy File    ${T}/Beach_left.jpg    ${TEMPDIR}/ref_copy.jpg
    Set Test Variable    ${REFERENCE_RUN}    False
    Run Keyword And Expect Error    The compared images are different.    IC.Compare Images    ${TEMPDIR}/ref_copy.jpg    ${T}/Beach_right.jpg

E11 Colour only change is detected
    Run Keyword And Expect Error    The compared images are different.    IC.Compare Images    ${O}/red.png    ${O}/green.png

E12 Different sizes fail with the dimension message
    Run Keyword And Expect Error    The compared images have different dimensions*    IC.Compare Images    ${T}/Beach_left.jpg    ${O}/beach_crop.png

E13 Pixel budget tolerates small change
    IC.Compare Images    ${O}/ref.png    ${O}/v_r_digit.png    max_diff_pixels=60

E14 Moved content within tolerance passes
    IC.Compare Images    ${O}/ref.png    ${O}/v_r_shift_2px.png    move_tolerance=3

E15 Moved content beyond tolerance fails
    Run Keyword And Expect Error    The compared images are different.    IC.Compare Images    ${O}/ref.png    ${O}/v_r_shift_2px.png    move_tolerance=1

E16 Template is found
    ${r}=    IC.Image Should Contain Template    ${T}/Beach_left.jpg    ${O}/beach_crop.png
    Log    ${r}

E17 Invalid screenshot format is rejected
    Run Keyword And Expect Error    *screenshot_format*    Import Library    ImageCompare    screenshot_format=gif    AS    BAD

E18 Equal images pass quickly
    IC.Compare Images    ${T}/Beach_left.jpg    ${T}/Beach_left.jpg

E19 Style change in place is not accepted as movement
    Run Keyword And Expect Error    The compared images are different.    IC.Compare Images    ${O}/button_ref.png    ${O}/button_fill_blue.png    move_tolerance=5
    Run Keyword And Expect Error    The compared images are different.    IC.Compare Images    ${O}/button_ref.png    ${O}/button_border_dark.png    move_tolerance=5
