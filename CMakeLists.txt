cmake_minimum_required(VERSION 3.16)
project(elmon_c C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_executable(cmonitor c/cmonitor.c)
if(CMAKE_C_COMPILER_ID MATCHES "GNU|Clang")
    target_compile_options(cmonitor PRIVATE -Wall -Wextra)
endif()
