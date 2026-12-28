cmake_minimum_required(VERSION 3.20)
project(SPRICE VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(sprice_planner STATIC cpp/src/grid_planner.cpp)
target_include_directories(sprice_planner PUBLIC cpp/include)

add_executable(sprice-demo main.cpp)
target_link_libraries(sprice-demo PRIVATE sprice_planner)

add_executable(sprice-planner-tests cpp/tests/grid_planner_tests.cpp)
target_link_libraries(sprice-planner-tests PRIVATE sprice_planner)

if(MSVC)
    target_compile_options(sprice_planner PRIVATE /W4 /permissive-)
    target_compile_options(sprice-demo PRIVATE /W4 /permissive-)
    target_compile_options(sprice-planner-tests PRIVATE /W4 /permissive-)
else()
    target_compile_options(sprice_planner PRIVATE -Wall -Wextra -Wpedantic -Wconversion)
    target_compile_options(sprice-demo PRIVATE -Wall -Wextra -Wpedantic -Wconversion)
    target_compile_options(sprice-planner-tests PRIVATE -Wall -Wextra -Wpedantic -Wconversion)
endif()

include(CTest)
if(BUILD_TESTING)
    add_test(NAME sprice_cpp_self_test COMMAND sprice-demo --self-test)
    add_test(NAME sprice_cpp_planner_tests COMMAND sprice-planner-tests)
endif()
