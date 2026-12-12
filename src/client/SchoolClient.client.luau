--!strict
-- Caixa de texto do quadro-negro do colégio (o servidor filtra e escreve).
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local remotes = ReplicatedStorage:WaitForChild("SchoolRemotes")
local openBoard = remotes:WaitForChild("OpenBoard") :: RemoteEvent
local writeBoard = remotes:WaitForChild("WriteBoard") :: RemoteEvent

local gui: ScreenGui? = nil

local function close()
	if gui then
		gui:Destroy()
		gui = nil
	end
end

openBoard.OnClientEvent:Connect(function(board: BasePart)
	close()
	local sg = Instance.new("ScreenGui")
	sg.Name = "BoardWrite"
	sg.ResetOnSpawn = false
	sg.IgnoreGuiInset = true

	local card = Instance.new("Frame")
	card.AnchorPoint = Vector2.new(0.5, 0.5)
	card.Position = UDim2.fromScale(0.5, 0.5)
	card.Size = UDim2.new(0.6, 0, 0, 220)
	card.BackgroundColor3 = Color3.fromHex("2F5D46")
	card.Parent = sg
	local ar = Instance.new("UISizeConstraint")
	ar.MaxSize = Vector2.new(560, 220)
	ar.MinSize = Vector2.new(300, 200)
	ar.Parent = card
	Instance.new("UICorner").Parent = card
	local st = Instance.new("UIStroke")
	st.Thickness = 4
	st.Color = Color3.fromHex("8A5A3C")
	st.Parent = card

	local title = Instance.new("TextLabel")
	title.BackgroundTransparency = 1
	title.Size = UDim2.new(1, -20, 0, 34)
	title.Position = UDim2.fromOffset(10, 8)
	title.Font = Enum.Font.PatrickHand
	title.TextScaled = true
	title.TextColor3 = Color3.fromHex("F4F1E8")
	title.Text = "黒板 · Escreva no quadro"
	title.Parent = card

	local box = Instance.new("TextBox")
	box.Size = UDim2.new(1, -20, 0, 100)
	box.Position = UDim2.fromOffset(10, 48)
	box.BackgroundColor3 = Color3.fromHex("244A38")
	box.TextColor3 = Color3.fromHex("F4F1E8")
	box.Font = Enum.Font.PatrickHand
	box.TextSize = 26
	box.TextWrapped = true
	box.ClearTextOnFocus = false
	box.MultiLine = true
	box.PlaceholderText = "até 80 letras…"
	box.Text = ""
	box.Parent = card
	box:GetPropertyChangedSignal("Text"):Connect(function()
		if #box.Text > 80 then
			box.Text = string.sub(box.Text, 1, 80)
		end
	end)

	local function button(txt: string, x: number, col: string, fn: () -> ())
		local b = Instance.new("TextButton")
		b.Size = UDim2.new(0.5, -15, 0, 44)
		b.Position = UDim2.new(x, if x == 0 then 10 else 5, 0, 160)
		b.BackgroundColor3 = Color3.fromHex(col)
		b.Font = Enum.Font.GothamBold
		b.TextSize = 20
		b.TextColor3 = Color3.new(1, 1, 1)
		b.Text = txt
		Instance.new("UICorner").Parent = b
		b.Parent = card
		b.Activated:Connect(fn)
	end
	button("Escrever", 0, "D88A2C", function()
		writeBoard:FireServer(board, box.Text)
		close()
	end)
	button("Fechar", 0.5, "5C6670", close)

	sg.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	gui = sg
	box:CaptureFocus()
end)
