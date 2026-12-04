const $ = (id) => document.getElementById(id);
const editor = $("editor");
const frame = $("editor-frame");

$("size").addEventListener("input", (e) => {
  editor.style.fontSize = `${e.target.value}px`;
  $("size-out").value = `${e.target.value}px`;
});

// 토글 버튼 하나 = 편집기 창 클래스 하나
const toggles = { bold: "bold", light: "light", liga: "no-liga" };
for (const [id, cls] of Object.entries(toggles)) {
  $(id).addEventListener("click", (e) => {
    const on = e.currentTarget.getAttribute("aria-pressed") !== "true";
    e.currentTarget.setAttribute("aria-pressed", String(on));
    // 리거처는 켜짐이 기본이라 꺼질 때 no-liga를 붙인다
    frame.classList.toggle(cls, id === "liga" ? !on : on);
  });
}

$("copy").addEventListener("click", async () => {
  const text = $("vscode-json").textContent;
  const status = $("copy-status");
  try {
    await navigator.clipboard.writeText(text);
    status.textContent = "복사했어요";
  } catch {
    // 클립보드 권한이 없으면 직접 복사할 수 있게 글자를 선택해 둔다
    getSelection().selectAllChildren($("vscode-json"));
    status.textContent = "복사하지 못했어요. 선택된 글자를 직접 복사해 주세요.";
  }
});
