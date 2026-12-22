#include <ava.h>
#include <cstdlib>
#include <iostream>
#include <memory>

int main() {
    ava_session_opts_v2 options{};
    options.struct_size = sizeof(options);
    options.principal_token = std::getenv("AVA_PRINCIPAL_TOKEN");
    ava_status status = AVA_OK;
    std::unique_ptr<ava_session_t, decltype(&ava_session_close)> session(
        ava_session_open_v2(&options, &status), ava_session_close);
    if (!session) {
        std::cerr << "Session open failed (" << status << ")\n";
        return 1;
    }
    std::unique_ptr<ava_result_t, decltype(&ava_result_free)> result(
        ava_select(session.get(), "SELECT 7 AS n", &status), ava_result_free);
    if (!result || status != AVA_OK || ava_result_ncols(result.get()) != 1 || ava_result_nrows(result.get()) != 1)
        return 2;
    ava_col_view col{};
    if (ava_result_page(result.get(), 0, 1, &col) != AVA_OK || col.nrows != 1 || !col.data)
        return 3;
    std::cout << ava_result_col_name(result.get(), 0) << ": " << col.nrows << " row\n";
}
