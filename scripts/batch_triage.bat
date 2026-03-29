@echo off
REM HIS Interface Error Triage - Batch Processing Script (Windows)
REM
REM 对目录下所有日志文件批量归因分析

setlocal enabledelayedexpansion

set "INPUT_DIR="
set "OUTPUT_DIR="
set "WORKERS=1"
set "FORMAT=plain"
set "MOCK_MODE="
set "VERBOSE="
set "RECURSIVE="

REM 解析参数
:parse_args
if "%~1"=="" goto args_done
if /i "%~1"=="-i" goto arg_input
if /i "%~1"=="--input" goto arg_input
if /i "%~1"=="-o" goto arg_output
if /i "%~1"=="--output" goto arg_output
if /i "%~1"=="-w" goto arg_workers
if /i "%~1"=="--workers" goto arg_workers
if /i "%~1"=="-f" goto arg_format
if /i "%~1"=="--format" goto arg_format
if /i "%~1"=="-m" goto arg_mock
if /i "%~1"=="--mock" goto arg_mock
if /i "%~1"=="-v" goto arg_verbose
if /i "%~1"=="--verbose" goto arg_verbose
if /i "%~1"=="-r" goto arg_recursive
if /i "%~1"=="--recursive" goto arg_recursive
if /i "%~1"=="-h" goto show_help
if /i "%~1"=="--help" goto show_help
echo Error: Unknown argument %~1
goto show_help

:arg_input
set "INPUT_DIR=%~2"
shift
shift
goto parse_args

:arg_output
set "OUTPUT_DIR=%~2"
shift
shift
goto parse_args

:arg_workers
set "WORKERS=%~2"
shift
shift
goto parse_args

:arg_format
set "FORMAT=%~2"
shift
shift
goto parse_args

:arg_mock
set "MOCK_MODE=--mock"
shift
goto parse_args

:arg_verbose
set "VERBOSE=--verbose"
shift
goto parse_args

:arg_recursive
set "RECURSIVE=1"
shift
goto parse_args

:args_done

REM 检查必需参数
if "%INPUT_DIR%"=="" (
    echo Error: Must specify input directory ^(-i/--input^)
    goto show_help
)

if not exist "%INPUT_DIR%" (
    echo Error: Input directory does not exist: %INPUT_DIR%
    exit /b 1
)

REM 设置默认输出目录
if "%OUTPUT_DIR%"=="" (
    set "OUTPUT_DIR=%INPUT_DIR%\batch_results"
)

REM 创建输出目录
if not exist "%OUTPUT_DIR%" mkdir "%OUTPUT_DIR%"

REM 统计变量
set "TOTAL_FILES=0"
set "SUCCESS_FILES=0"
set "FAIL_FILES=0"

echo ========================================
echo   HIS Interface Error Triage - Batch
echo ========================================
echo Input Directory: %INPUT_DIR%
echo Output Directory: %OUTPUT_DIR%
echo Workers: %WORKERS%
echo Format: %FORMAT%
echo Mock Mode: %MOCK_MODE%
echo ========================================
echo.

REM 获取文件数量
set "FILE_COUNT=0"
for %%f in ("%INPUT_DIR%\*.log" "%INPUT_DIR%\*.txt" "%INPUT_DIR%\*.json" "%INPUT_DIR%\*.xml" "%INPUT_DIR%\*.hl7") do (
    if exist "%%f" (
        set /a FILE_COUNT+=1
    )
)

if "%RECURSIVE%"=="1" (
    for /r "%INPUT_DIR%" %%f in (*.log *.txt *.json *.xml *.hl7) do (
        if exist "%%f" (
            set /a FILE_COUNT+=1
        )
    )
)

echo Total files found: %FILE_COUNT%
echo.

if %FILE_COUNT%==0 (
    echo Warning: No log files found in %INPUT_DIR%
    exit /b 0
)

set "PROCESSED=0"

REM 串行处理（WORKERS=1 或默认）
if "%WORKERS%"=="1" (
    echo Starting serial processing...
    for %%f in ("%INPUT_DIR%\*.log" "%INPUT_DIR%\*.txt" "%INPUT_DIR%\*.json" "%INPUT_DIR%\*.xml" "%INPUT_DIR%\*.hl7") do (
        if exist "%%f" (
            call :process_file "%%f"
        )
    )

    if "%RECURSIVE%"=="1" (
        for /r "%INPUT_DIR%" %%f in (*.log *.txt *.json *.xml *.hl7) do (
            if exist "%%f" (
                call :process_file "%%f"
            )
        )
    )
) else (
    echo Starting parallel processing ^(workers=%WORKERS%^)...
    echo Note: Windows batch does not support true parallel processing.
    echo       Processing serially with worker count hint stored in config.
    for %%f in ("%INPUT_DIR%\*.log" "%INPUT_DIR%\*.txt" "%INPUT_DIR%\*.json" "%INPUT_DIR%\*.xml" "%INPUT_DIR%\*.hl7") do (
        if exist "%%f" (
            call :process_file "%%f"
        )
    )

    if "%RECURSIVE%"=="1" (
        for /r "%INPUT_DIR%" %%f in (*.log *.txt *.json *.xml *.hl7) do (
            if exist "%%f" (
                call :process_file "%%f"
            )
        )
    )
)

echo.
echo ========================================
echo   Batch Processing Complete
echo ========================================
echo Success: %SUCCESS_FILES%
echo Failed: %FAIL_FILES%
echo ========================================

REM 生成汇总报告
call :generate_summary_report

exit /b 0

:process_file
set "INPUT_FILE=%~1"
set "FILENAME=%~nx1"
set "BASENAME=%~n1"

REM 构建输出文件名
set "OUTPUT_FILE=%OUTPUT_DIR%\%BASENAME%_result.txt"

set /a PROCESSED+=1
echo [%PROCESSED%/%FILE_COUNT%] Processing: %FILENAME%

REM 执行分析命令
his-triage analyze "%INPUT_FILE%" --format %FORMAT% %MOCK_MODE% %VERBOSE% -o "%OUTPUT_FILE%" >nul 2>&1

if errorlevel 1 (
    echo [-] %FILENAME% - FAILED
    set /a FAIL_FILES+=1
) else (
    echo [+] %FILENAME% - SUCCESS
    set /a SUCCESS_FILES+=1
)

goto :eof

:generate_summary_report
set "SUMMARY_FILE=%OUTPUT_DIR%\batch_summary_%date:~0,4%%date:~5,2%%date:~8,2%_%time:~0,2%%time:~3,2%%time:~6,2%.txt"
set "SUMMARY_FILE=%SUMMARY_FILE: =0%"

(
    echo HIS Interface Error Triage - Batch Summary Report
    echo Generated: %date% %time%
    echo ================================================
    echo.
    echo Statistics:
    echo   Total Files: %FILE_COUNT%
    echo   Success: %SUCCESS_FILES%
    echo   Failed: %FAIL_FILES%
    echo.
    echo Configuration:
    echo   Input Directory: %INPUT_DIR%
    echo   Output Directory: %OUTPUT_DIR%
    echo   Workers: %WORKERS%
    echo   Format: %FORMAT%
    echo   Mock Mode: %MOCK_MODE%
) > "%SUMMARY_FILE%"

echo.
echo Summary report saved: %SUMMARY_FILE%
goto :eof

:show_help
echo Usage: batch_triage.bat [options]
echo.
echo Options:
echo   -i, --input ^<dir^>       Input directory ^(required^)
echo   -o, --output ^<dir^>       Output directory ^(default: inputdir^\batch_results^)
echo   -w, --workers ^<n^>        Number of parallel workers ^(default: 1^)
echo   -f, --format ^<format^>    Output format: plain/markdown/json ^(default: plain^)
echo   -m, --mock                 Use mock mode ^(no real LLM API calls^)
echo   -v, --verbose             Verbose output
echo   -r, --recursive           Process subdirectories recursively
echo   -h, --help                Show this help message
echo.
echo Examples:
echo   batch_triage.bat -i .\data -w 4 -m -v
echo   batch_triage.bat --input C:\logs\his --format markdown --output C:\temp\results
exit /b 1
endlocal