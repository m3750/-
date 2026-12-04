from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text()
start = text.index('<DataTemplate x:Key="ProjectCard">')
end = text.index('</StackPanel></DataTemplate></Grid.Resources>', start)
template = text[start:end] + '</StackPanel></DataTemplate>'
solo = template.replace('x:Key="ProjectCard"><StackPanel>', 'x:Key="IndependentCard"><Grid><Grid.RowDefinitions><RowDefinition Height="*"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>', 1)
solo = solo.replace('Padding="7" Height="118"', 'Padding="5"').replace('Padding="0" Margin="0,2"', 'VerticalContentAlignment="Stretch" Padding="0" Margin="0,2"', 1)
solo = solo.replace('</Button><ItemsControl ItemsSource="{Binding Choices}">','</Button><ScrollViewer Grid.Row="1" MaxHeight="50" VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Disabled"><ItemsControl ItemsSource="{Binding Choices}">',1)
solo = solo.replace('</ItemsControl></StackPanel></DataTemplate>', '</ItemsControl></ScrollViewer></Grid></DataTemplate>')
text = text.replace('</Grid.Resources>',solo+'</Grid.Resources>',1)
text = text.replace('<ScrollViewer Grid.Column="1" Visibility="{Binding TreeVisible}"','<ScrollViewer x:Name="DCM482Trees" Grid.Column="1" Visibility="{Binding TreeVisible}"')
start = text.index('<ScrollViewer Grid.Column="{Binding SoloColumn}"')
end = text.index('</ScrollViewer>',start)+len('</ScrollViewer>')
text = text[:start]+'''<Grid Grid.Column="{Binding SoloColumn}" Grid.ColumnSpan="{Binding SoloSpan}" Margin="8,8,0,2">
<Grid.RowDefinitions><RowDefinition Height="Auto"/><RowDefinition Height="*"/><RowDefinition Height="Auto"/></Grid.RowDefinitions>
<TextBlock Text="{Binding SoloHeading}" Foreground="#FFBCD5DA" FontSize="16"/>
<ItemsControl Grid.Row="1" ItemsSource="{Binding Singles}" ItemTemplate="{StaticResource IndependentCard}"><ItemsControl.ItemsPanel><ItemsPanelTemplate><UniformGrid Rows="5" Columns="1"/></ItemsPanelTemplate></ItemsControl.ItemsPanel></ItemsControl>
<StackPanel Grid.Row="2" Orientation="Horizontal" Visibility="{Binding PageNav}"><Button Content="이전" Command="{Binding Prev}"/><TextBlock Text="{Binding PageText}" Margin="6,3"/><Button Content="다음" Command="{Binding Next}"/></StackPanel></Grid>'''+text[end:]
buy='<Button Grid.Column="2" Content="연구 시작"'
start=text.index(buy);end=text.index('/>',start)+2
btn=text[start:end].replace('Grid.Column="2" ','')
text=text[:start]+'<StackPanel Grid.Column="2" Orientation="Horizontal" VerticalAlignment="Center" Visibility="{Binding ShowStart}"><CheckBox IsChecked="{Binding Rush, Mode=TwoWay}" Content="집중 연구 (+50% 비용 · 기간 절반)" Margin="3,0,8,0"/>'+btn+'</StackPanel>'+text[end:]
import xml.etree.ElementTree as ET
ET.fromstring('<root xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">'+text+'</root>')
Path(sys.argv[2]).write_text(text)
