(async () => {
    const deleteButtons = [...document.querySelectorAll('.action.delete[data-cart-item]')];
    if (deleteButtons.length === 0) {
        console.log('❌ Không tìm thấy sản phẩm nào trong giỏ hàng.');
        return;
    }

    for (const btn of deleteButtons) {
        btn.click(); // Bấm nút delete để hiện modal

        // Đợi modal hiện ra
        await new Promise((resolve) => {
            const interval = setInterval(() => {
                const modalOkBtn = document.querySelector('.modal-inner-wrap button.action-accept');
                if (modalOkBtn) {
                    modalOkBtn.click(); // Bấm nút OK
                    clearInterval(interval);
                    resolve();
                }
            }, 200);
        });

        // Đợi một chút để request gửi đi trước khi tiếp tục item khác
        await new Promise((r) => setTimeout(r, 1000));
    }

    console.log('✅ Đã xóa xong. Reload trang...');
})();
